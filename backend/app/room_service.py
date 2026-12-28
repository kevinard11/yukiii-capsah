"""Jalankan satu permintaan dalam satu transaksi, termasuk penilaian grup."""

import secrets
from collections.abc import Callable
from contextlib import AbstractContextManager
from typing import Protocol

from .club_rules import CLUB_ACTIONS, reserved
from .engine.cards import require
from .engine.game import create, prepare, view
from .game_actions import apply_action, tick


class RoomRepository(Protocol):
    def unchanged(self, code, stamp, uid): ...
    def lock_room(self, code): ...
    def save(self, code, members, state): ...
    def recent(self, uid): ...
    def leaderboard(self): ...
    def purge_guests(self): ...
    def clubs_for(self, uid): ...
    def manage(self, user, action): ...
    def membership(self, club, uid): ...
    def opener(self, club, member): ...
    def award(self, state, members): ...


bots = ["Nara", "Bima", "Sora", "Luna", "Rio", "Ayu", "Jati", "Awan", "Mika"]


def removed_view(code, state):
    return {
        "code": code,
        "done": True,
        "removed": True,
        "history": [],
        "hand": [],
        "names": [],
        "version": len(state["history"]),
    }


def waiting_view(state):
    if state.get("stopped"):
        return {
            "done": True,
            "stopped": True,
            "names": state["names"],
            "history": [],
            "hand": [],
        }
    elif state.get("lobby"):
        return {
            "lobby": True,
            "openingName": state.get("openingName"),
            "clubTitle": state.get("clubTitle"),
            "names": state["names"],
            "players": state["rules"]["players"],
        }


def is_owner(state, seat, uid):
    return (
        seat == state.get("host", 0)
        and not uid.startswith("guest-")
        and not state.get("local")
    )


def seat_view(code, uid, members, state):
    # Jangan pernah mengirim keadaan bersama langsung ke WebSocket.
    require(uid in members, "Sesi berakhir. Silakan masuk kembali.")
    seat = members.index(uid)
    if seat in state.get("kicked", []):
        return removed_view(code, state)
    owner = is_owner(state, seat, uid)
    if state.get("stopped") or state.get("lobby"):
        data = waiting_view(state)
    else:
        data = view(state, state["turn"] if state.get("local") else seat)
    return dict(code=code, owner=owner, **data)


def list_games(repo, uid, name, guest):
    return {
        "name": name,
        "guest": guest,
        "games": repo.recent(uid),
        "clubs": [] if guest else repo.clubs_for(uid),
        "ranking": [] if guest else repo.leaderboard(),
    }


def create_room(repo, uid, name, guest, a):
    lobby = a.action == "room"
    require(not lobby or not guest, "Login KevInside untuk bermain bersama.")
    if guest:
        repo.purge_guests()
    code = secrets.token_hex(5).upper()
    rules = a.rules.model_dump()
    require(
        not a.first_member or (lobby and a.club),
        "Pembuka grup hanya untuk ruang grup.",
    )
    title = repo.membership(a.club, uid) if lobby and a.club else None
    opener = repo.opener(a.club, a.first_member) if a.first_member else None
    if opener:
        # Validasi dek sebagai pembuka manual. Kursi asli baru diketahui saat meja penuh.
        rules["first"] = 0
    members = [uid]
    names = [name] + bots[: rules["players"] - 1]
    if a.action == "local":
        names = [n.strip() for n in a.names]
        require(
            len(names) == rules["players"]
            and all(1 <= len(n) <= 20 for n in names)
            and len({n.casefold() for n in names}) == len(names),
            "Isi nama berbeda untuk setiap pemain.",
        )
        state = create(rules, names, len(names))
        state["local"] = True
    else:
        state = create(rules, names, 1)
    if lobby:
        state = {"lobby": True, "names": [name], "rules": rules}
        if a.club:
            state.update(club=a.club, clubTitle=title)
            if opener:
                state.update(openingAccount=opener.account, openingName=opener.nickname)
    return code, members, state


def join_room(repo, uid, name, guest, members, state):
    require(
        not guest and state.get("lobby"),
        "Ruang sudah penuh, ditutup, atau sesi berakhir.",
    )
    if state.get("club"):
        repo.membership(state["club"], uid)
    first = state.get("openingAccount")
    require(
        not reserved(first, members, state["rules"]["players"], uid),
        "Kursi terakhir dicadangkan untuk pembuka.",
    )
    members.append(uid)
    state["names"].append(name)
    if len(members) == state["rules"]["players"]:
        if first:
            state["rules"]["first"] = members.index(first)
        game = create(state["rules"], state["names"], len(members))
        if state.get("club"):
            game.update(club=state["club"], clubTitle=state["clubTitle"])
        state = game
    return state


class RoomService:
    def __init__(
        self, transaction: Callable[[], AbstractContextManager[RoomRepository]]
    ):
        self.transaction = transaction

    def read_table(self, code, uid, stamp=None):
        """Ambil satu keadaan meja per interval, termasuk transisi otomatis."""
        with self.transaction() as repo:
            if stamp is not None and repo.unchanged(code, stamp, uid):
                return None
            members, state, stamp = repo.lock_room(code)
            require(uid in members, "Sesi berakhir. Silakan masuk kembali.")
            playing = not (state.get("lobby") or state.get("stopped"))
            if playing and tick(state):
                repo.award(state, members)
                repo.save(code, members, state)
                stamp = None
            # Timer, persiapan, voting, dan bot harus tetap maju tanpa aksi HTTP.
            if playing and not state["done"] and (
                state.get("preparing")
                or state.get("ballot")
                or state.get("deadline")
                or state["turn"] >= state["humans"]
            ):
                stamp = None
            return members, state, stamp

    def process(self, user, a):
        uid, name = user
        guest = uid.startswith("guest-")
        with self.transaction() as repo:
            if a.action == "club_list":
                require(not guest, "Masuk kembali melalui KevInside.")
                return {"clubs": repo.clubs_for(uid)}
            if a.action in CLUB_ACTIONS:
                repo.manage(user, a)
                return {"clubs": repo.clubs_for(uid)}
            if a.action == "list":
                return list_games(repo, uid, name, guest)
            code = a.code
            dirty = False
            if a.action in ("new", "room", "local"):
                code, members, state = create_room(repo, uid, name, guest, a)
                dirty = True
            else:
                members, state, _ = repo.lock_room(code)
                if a.action == "join" and uid not in members:
                    state = join_room(repo, uid, name, guest, members, state)
                    dirty = True
                require(uid in members, "Sesi berakhir. Silakan masuk kembali.")
            seat = members.index(uid)
            owner = is_owner(state, seat, uid)
            if seat in state.get("kicked", []):
                require(a.action in ("read", "join"), "Anda sudah dikeluarkan.")
                return removed_view(code, state)
            if a.action == "stop":
                require(
                    owner and not state.get("done") and not state.get("ballot"),
                    "Hanya pemilik dapat menghentikan permainan aktif.",
                )
                state.update(
                    done=True,
                    stopped=True,
                    lobby=False,
                    results=["Dihentikan"] * len(state["names"]),
                )
                dirty = True
            if state.get("stopped") or state.get("lobby"):
                data = waiting_view(state)
            else:
                if dirty:
                    prepare(state)
                else:
                    dirty = tick(state, a.action != "chat")
                reveal = False
                if not dirty:
                    # Pada perangkat bersama, pemilik sesi dan kursi aktif bisa berbeda.
                    player = state["turn"] if state.get("local") else seat
                    dirty, reveal, suggestion = apply_action(state, player, seat, a)
                    if suggestion is not None:
                        return {"hint": suggestion}
                player = state["turn"] if state.get("local") else seat
                data = view(state, player, reveal=reveal)
                owner = is_owner(state, seat, uid)
            if dirty:
                repo.award(state, members)
                repo.save(code, members, state)
            return dict(code=code, owner=owner, **data)

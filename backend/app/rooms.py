"""Penyimpanan pertandingan dan validasi akses pada transaksi PostgreSQL."""

import os
import secrets
import time

from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.dialects.postgresql import JSONB

from . import clubs
from .engine import voting
from .engine.cards import classify, require
from .engine.game import (
    auto_turn,
    can_vote_offer,
    create,
    hint,
    inherit,
    offer_action,
    play,
    prepare,
    ready,
    repair_offer,
    skip_early,
    view,
    vote_kick,
)

db = create_engine(
    os.environ["DATABASE_URL"], pool_size=4, max_overflow=2, pool_pre_ping=True
)
bots = ["Nara", "Bima", "Sora", "Luna", "Rio", "Ayu", "Jati", "Awan", "Mika"]


OFFER_ACTIONS = {"offer", "cancel_offer", "accept", "reject"}
TURN_ACTIONS = OFFER_ACTIONS | {"play", "play_offer", "hint", "inherit"}


def save(conn, code, members, state):
    stmt = text("""INSERT INTO rooms(code,members,state) VALUES(:c,:m,:s)
      ON CONFLICT(code) DO UPDATE SET members=:m,state=:s,updated_at=now()""").bindparams(
        bindparam("m", type_=JSONB), bindparam("s", type_=JSONB)
    )
    conn.execute(stmt, {"c": code, "m": members, "s": state})


def leaderboard(conn):
    # Hanya hasil multiplayer. Jangan ikutkan ID akun dalam respons publik.
    rows = conn.execute(
        text("""
        WITH results AS (
            SELECT member, state->'names'->>(seat::int-1) AS name, updated_at,
                   CASE WHEN (state->'results') ? 'Bomb Winner'
                     THEN state->'results'->>(seat::int-1)='Bomb Winner'
                     ELSE state->'finish'->>0=(seat-1)::text END AS won
            FROM rooms CROSS JOIN LATERAL jsonb_array_elements_text(members)
              WITH ORDINALITY AS seats(member,seat)
            WHERE jsonb_array_length(members)>1 AND NOT (state ? 'club') AND state->>'done'='true' AND state->>'stopped' IS DISTINCT FROM 'true'
        )
        SELECT (array_agg(name ORDER BY updated_at DESC))[1], count(*), count(*) FILTER (WHERE won)
        FROM results GROUP BY member ORDER BY 3 DESC,2 DESC LIMIT 10
    """)
    )
    return [{"name": name, "games": games, "wins": wins} for name, games, wins in rows]


def tick(state, allow_auto=True):
    # Meja lama masih menyimpan pembanding full house tiga elemen.
    top = state["top"]
    if top and top["key"][0] == 30 and len(top["key"]) == 3:
        top["key"] = classify([face for _, face in top["moves"]])
    return repair_offer(state) or (allow_auto and auto_turn(state))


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


def read_table(code, uid):
    """Ambil satu keadaan meja per interval, termasuk transisi otomatis."""
    with db.begin() as conn:
        row = conn.execute(
            text("SELECT members,state FROM rooms WHERE code=:c FOR UPDATE"),
            {"c": code},
        ).first()
        require(row, "Meja tidak ditemukan.")
        members, state = row
        require(uid in members, "Sesi berakhir. Silakan masuk kembali.")
        if not state.get("lobby") and not state.get("stopped") and tick(state):
            clubs.award(conn, state, members)
            save(conn, code, members, state)
        return members, state


def seat_view(code, uid, members, state):
    # Jangan pernah mengirim keadaan bersama langsung ke WebSocket.
    require(uid in members, "Sesi berakhir. Silakan masuk kembali.")
    seat = members.index(uid)
    if seat in state.get("kicked", []):
        return removed_view(code, state)
    owner = seat == state.get("host", 0) and not uid.startswith("guest-") and not state.get("local")
    if state.get("stopped") or state.get("lobby"):
        data = waiting_view(state)
    else:
        data = view(state, state["turn"] if state.get("local") else seat)
    return dict(code=code, owner=owner, **data)


def process(user, a):
    uid, name = user
    guest = uid.startswith("guest-")
    with db.begin() as conn:
        if a.action == "club_list":
            require(not guest, "Masuk kembali melalui KevInside.")
            return {"clubs": clubs.clubs_for(conn, uid)}
        if a.action in clubs.ACTIONS:
            clubs.manage(conn, user, a)
            return {"clubs": clubs.clubs_for(conn, uid)}
        if a.action == "list":
            rows = conn.execute(
                text("""SELECT code,state->>'done',state->'results',members,state->'names',state->>'clubTitle'
                FROM rooms WHERE members @> jsonb_build_array(CAST(:uid AS text))
                ORDER BY updated_at DESC LIMIT 30"""),
                {"uid": uid},
            )
            games = [
                {
                    "code": c,
                    "done": d == "true",
                    "result": r[m.index(uid)] if r else "",
                    "names": n,
                    "clubTitle": club_title,
                }
                for c, d, r, m, n, club_title in rows
            ]
            return {
                "name": name,
                "guest": guest,
                "games": games,
                "clubs": [] if guest else clubs.clubs_for(conn, uid),
                "ranking": [] if guest else leaderboard(conn),
            }
        code = a.code
        dirty = False
        if a.action in ("new", "room", "local"):
            lobby = a.action == "room"
            require(not lobby or not guest, "Login KevInside untuk bermain bersama.")
            if guest:
                conn.execute(
                    text("""DELETE FROM rooms WHERE members->>0 LIKE 'guest-%'
                    AND updated_at < now() - interval '24 hours'""")
                )
            code = secrets.token_hex(5).upper()
            rules = a.rules.model_dump()
            require(
                not a.first_member or (lobby and a.club),
                "Pembuka grup hanya untuk ruang grup.",
            )
            title = clubs.membership(conn, a.club, uid) if lobby and a.club else None
            opener = (
                clubs.opener(conn, a.club, a.first_member) if a.first_member else None
            )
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
                        state.update(
                            openingAccount=opener.account, openingName=opener.nickname
                        )
            dirty = True
        else:
            row = conn.execute(
                text("SELECT members,state FROM rooms WHERE code=:c FOR UPDATE"),
                {"c": code},
            ).first()
            require(row, "Meja tidak ditemukan.")
            members, state = row
            if a.action == "join" and uid not in members:
                require(
                    not guest and state.get("lobby"),
                    "Ruang sudah penuh, ditutup, atau sesi berakhir.",
                )
                if state.get("club"):
                    clubs.membership(conn, state["club"], uid)
                first = state.get("openingAccount")
                require(
                    not clubs.reserved(first, members, state["rules"]["players"], uid),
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
                dirty = True
            require(uid in members, "Sesi berakhir. Silakan masuk kembali.")
        seat = members.index(uid)
        owner = seat == state.get("host", 0) and not guest and not state.get("local")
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
            if state.get("local"):
                seat = state["turn"]
            reveal = False
            if not dirty:
                if state.get("ballot"):
                    require(
                        a.action in ("vote", "read", "join"), "Tunggu voting selesai."
                    )
                if a.action in ("kick", "vote"):
                    require(a.version == len(state["history"]), "Giliran berubah.")
                    if a.action == "kick":
                        voting.propose(state, seat, a.target)
                    else:
                        vote_kick(state, seat, a.agree)
                    dirty = True
                if a.action == "ready":
                    ready(state, members.index(uid))
                    dirty = True
                if a.action == "chat":
                    message = a.message.strip()
                    require(
                        not state["done"] and bool(message) != bool(a.sticker),
                        "Kirim teks atau satu stiker.",
                    )
                    messages = state.setdefault("chat", [])
                    now = time.time()
                    require(
                        not any(
                            m["player"] == seat and now - m["time"] < 0.6
                            for m in messages
                        ),
                        "Tunggu sebentar sebelum mengirim lagi.",
                    )
                    messages.append(
                        {
                            "player": seat,
                            "text": message,
                            "sticker": a.sticker,
                            "time": now,
                        }
                    )
                    state["chat"] = messages[-40:]
                    dirty = True
                if a.action == "skip":
                    target = a.target if state.get("local") else seat
                    require(
                        target is not None
                        and target < len(state["names"])
                        and a.version == len(state["history"]),
                        "Periksa giliran.",
                    )
                    skip_early(state, target)
                    if state.get("local") and state.get("opened_version") == a.version:
                        state["opened_version"] += 1
                    dirty = True
                if a.action == "open":
                    require(
                        state.get("local") and a.version == len(state["history"]),
                        "Giliran berubah.",
                    )
                    if a.target is not None:
                        require(
                            can_vote_offer(state, a.target), "Pemilih tidak tersedia."
                        )
                        state["turn"] = a.target
                    state["opened_version"] = a.version
                    reveal = True
                    dirty = True
                if state.get("local") and a.action in TURN_ACTIONS | {
                    "arrange",
                    "group",
                }:
                    require(
                        state.get("opened_version") == len(state["history"]),
                        "Buka kartu terlebih dahulu.",
                    )
                if a.action in {"arrange", "group"}:
                    hand = state["hands"][seat]
                    moved = a.order if a.action == "group" else a.regroup
                    require(
                        not state["done"]
                        and a.version == len(state["history"])
                        and a.order
                        and set(moved) <= set(hand),
                        "Periksa kartu yang dipisahkan.",
                    )
                    if a.action == "arrange":
                        require(
                            sorted(a.order) == sorted(hand),
                            "Susunan kartu tidak cocok.",
                        )
                        state["hands"][seat] = a.order
                    # Pindah dek dan ubah urutan dalam transaksi yang sama.
                    if moved:
                        groups = state.setdefault("groups", {}).setdefault(
                            str(seat), {}
                        )
                        for card in moved:
                            if a.group:
                                groups[str(card)] = a.group
                            else:
                                groups.pop(str(card), None)
                    reveal = True
                    dirty = True
                if a.action in TURN_ACTIONS:
                    version = len(state["history"])
                    if state.get("preparing"):
                        require(a.action == "hint", "Masih dalam persiapan.")
                        require(a.version == version, "Giliran sudah berubah.")
                        # Setiap kursi boleh menyusun tangan sendiri sebelum giliran pertama.
                        groups = state.get("groups", {}).get(str(seat), {})
                        main = [c for c in state["hands"][seat] if str(c) not in groups]
                        return {
                            "hint": hint(
                                main, None, {**state["rules"], "level": "medium"}, a.offset
                            )
                        }
                    if a.action in ("accept", "reject") and not state.get("local"):
                        # Kunci baris menyerialkan suara. Versi lama hanya sah untuk tawaran yang sama.
                        offer = state.get("offer") or {}
                        require(
                            offer.get("openedAtVersion", version)
                            <= a.version
                            <= version
                            and can_vote_offer(state, seat),
                            "Suara sudah diberikan atau penawaran berakhir.",
                        )
                    else:
                        require(
                            not state["done"]
                            and a.version == version
                            and state["turn"] == seat,
                            "Giliran sudah berubah.",
                        )
                    if a.action in OFFER_ACTIONS:
                        offer_action(state, seat, a.action, a.moves)
                    elif state.get("offer"):
                        raise ValueError("Selesaikan penawaran terlebih dahulu.")
                    elif a.action == "inherit":
                        inherit(state, seat, a.target)
                    elif a.action == "hint":
                        require(
                            not state.get("waris"), "Pilih pembuka putaran berikutnya."
                        )
                        return {
                            "hint": hint(
                                state["hands"][seat],
                                state["top"],
                                {**state["rules"], "level": "medium"},
                                a.offset,
                                bool(state.get("reactions")),
                                raise_only=seat in state["leaders"],
                            )
                        }
                    else:
                        play(
                            state,
                            seat,
                            a.moves,
                            a.sign,
                            propose=a.action == "play_offer",
                        )
                        # Penawar masih memegang perangkat sampai kartu tawaran dikirim.
                        if (
                            state.get("local")
                            and state.get("offer")
                            and state["turn"] == seat
                        ):
                            state["opened_version"] = len(state["history"])
                            reveal = True
                    dirty = True
            if state.get("local"):
                seat = state["turn"]
            data = view(state, seat, reveal=reveal)
            owner = (
                seat == state.get("host", 0) and not guest and not state.get("local")
            )
        if dirty:
            clubs.award(conn, state, members)
            save(conn, code, members, state)
        return dict(code=code, owner=owner, **data)

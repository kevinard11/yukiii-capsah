"""Aturan aksi meja tanpa akses ke database atau transport."""

from .chat import send_chat
from .engine import voting
from .engine.cards import classify, require
from .engine.game import (
    auto_turn,
    can_vote_offer,
    hint,
    inherit,
    offer_action,
    play,
    ready,
    repair_offer,
    skip_early,
    vote_kick,
)

OFFER_ACTIONS = {"offer", "cancel_offer", "accept", "reject"}
TURN_ACTIONS = OFFER_ACTIONS | {"play", "play_offer", "hint", "inherit"}


def tick(state, allow_auto=True):
    # Meja lama masih menyimpan pembanding full house tiga elemen.
    top = state["top"]
    if top and top["key"][0] == 30 and len(top["key"]) == 3:
        top["key"] = classify([face for _, face in top["moves"]])
    return repair_offer(state) or (allow_auto and auto_turn(state))


def arrange_cards(state, seat, a):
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
        groups = state.setdefault("groups", {}).setdefault(str(seat), {})
        for card in moved:
            if a.group:
                groups[str(card)] = a.group
            else:
                groups.pop(str(card), None)


def suggest(state, seat, offset):
    hand = state["hands"][seat]
    rules = {**state["rules"], "level": "medium"}
    if state.get("preparing"):
        # Saat persiapan hanya sarankan kartu yang masih berada di dek utama.
        groups = state.get("groups", {}).get(str(seat), {})
        hand = [card for card in hand if str(card) not in groups]
        return hint(hand, None, rules, offset)
    require(not state.get("waris"), "Pilih pembuka putaran berikutnya.")
    return hint(
        hand,
        state["top"],
        rules,
        offset,
        bool(state.get("reactions")),
        raise_only=seat in state["leaders"],
    )


def validate_turn(state, seat, a):
    version = len(state["history"])
    if state.get("preparing"):
        require(a.action == "hint", "Masih dalam persiapan.")
        require(a.version == version, "Giliran sudah berubah.")
        return
    if a.action in ("accept", "reject") and not state.get("local"):
        # Kunci baris menyerialkan suara. Versi lama hanya sah untuk tawaran yang sama.
        offer = state.get("offer") or {}
        require(
            offer.get("openedAtVersion", version) <= a.version <= version
            and can_vote_offer(state, seat),
            "Suara sudah diberikan atau penawaran berakhir.",
        )
    else:
        require(
            not state["done"] and a.version == version and state["turn"] == seat,
            "Giliran sudah berubah.",
        )


def apply_action(state, seat, member, a):
    """Kembalikan perubahan, izin membuka tangan lokal, dan petunjuk privat."""
    dirty = reveal = False
    if state.get("ballot"):
        require(a.action in ("vote", "read", "join"), "Tunggu voting selesai.")
    if a.action in ("kick", "vote"):
        require(a.version == len(state["history"]), "Giliran berubah.")
        if a.action == "kick":
            voting.propose(state, seat, a.target)
        else:
            vote_kick(state, seat, a.agree)
        dirty = True
    elif a.action == "ready":
        ready(state, member)
        dirty = True
    elif a.action == "chat":
        send_chat(state, seat, a)
        dirty = True
    elif a.action == "skip":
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
    elif a.action == "open":
        require(
            state.get("local") and a.version == len(state["history"]),
            "Giliran berubah.",
        )
        if a.target is not None:
            require(can_vote_offer(state, a.target), "Pemilih tidak tersedia.")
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
        arrange_cards(state, seat, a)
        reveal = dirty = True
    elif a.action in TURN_ACTIONS:
        validate_turn(state, seat, a)
        if a.action in OFFER_ACTIONS:
            offer_action(state, seat, a.action, a.moves)
        elif state.get("offer"):
            raise ValueError("Selesaikan penawaran terlebih dahulu.")
        elif a.action == "inherit":
            inherit(state, seat, a.target)
        elif a.action == "hint":
            return False, False, suggest(state, seat, a.offset)
        else:
            play(
                state,
                seat,
                a.moves,
                a.sign,
                propose=a.action == "play_offer",
            )
            # Penawar masih memegang perangkat sampai kartu tawaran dikirim.
            if state.get("local") and state.get("offer") and state["turn"] == seat:
                state["opened_version"] = len(state["history"])
                reveal = True
        dirty = True
    return dirty, reveal, None

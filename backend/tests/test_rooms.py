"""Uji transaksi sungguhan di database uji terpisah dengan skema Alembic."""

import os
import secrets

import pytest


@pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL khusus uji"
)
def test_private_match(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["CAPSAH_TEST_DATABASE"])
    from sqlalchemy import text

    from app.database import db
    from app.main import Action, Rules
    from app.rooms import process

    a = (secrets.token_hex(), "Uji satu")
    b = (secrets.token_hex(), "Uji dua")
    lobby = process(
        a,
        Action(
            action="room", rules=Rules(players=2, first=0, excluded=list(range(2, 54)))
        ),
    )
    code = lobby["code"]
    try:
        other = process(b, Action(action="join", code=code))
        assert other["preparing"] and not other["deadline"]
        # Pemain kedua boleh meminta saran sebelum giliran pembuka.
        request = Action(action="hint", code=code, version=0)
        card = other["hand"][0]
        assert process(b, request)["hint"] == [(card, card)]
        grouped = process(b, Action(action="group", code=code, version=0, order=[card], group=1))
        assert grouped["preparing"] == other["preparing"] and not grouped["ready"]
        assert not grouped["history"] and grouped["turn"] == 0
        assert process(b, request)["hint"] == []
        assert process(a, request)["hint"][0][0] != card
        process(a, Action(action="ready", code=code))
        with pytest.raises(ValueError, match="persiapan"):
            process(a, Action(action="play", code=code, version=0))
        process(b, Action(action="ready", code=code))
        assert "hands" not in other and len(other["hand"]) == 1
        with pytest.raises(ValueError):
            process(("outsider", "C"), Action(action="read", code=code))
        snapshot = process(a, Action(action="read", code=code))
        with pytest.raises(ValueError):
            process(
                a,
                Action(
                    action="play",
                    code=code,
                    moves=[(other["hand"][0], other["hand"][0])],
                    version=0,
                ),
            )
        c = snapshot["hand"][0]
        result = process(a, Action(action="play", code=code, moves=[(c, c)], version=0))
        assert result["done"] and result["finish"] == [0]
        summary = process(a, Action(action="list"))
        assert summary["games"][0]["done"]
        assert any(r["name"] == a[1] and r["wins"] == 1 for r in summary["ranking"])
    finally:
        with db.begin() as conn:
            conn.execute(text("DELETE FROM rooms WHERE code=:code"), {"code": code})


@pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL khusus uji"
)
def test_handoff_and_stop(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["CAPSAH_TEST_DATABASE"])
    from app.main import Action, Rules
    from app.rooms import process

    guest = ("guest-abc", "Anda")
    start = process(
        guest,
        Action(action="local", rules=Rules(players=2, first=0), names=["Ana", "Bayu"]),
    )
    assert not start["hand"] and "hands" not in start
    code = start["code"]
    with pytest.raises(ValueError, match="Buka kartu"):
        process(guest, Action(action="hint", code=code, version=0))
    process(guest, Action(action="ready", code=code))
    with pytest.raises(ValueError, match="Buka kartu"):
        process(guest, Action(action="hint", code=code, version=0))
    hand = process(guest, Action(action="open", code=code, version=0))["hand"]
    process(guest, Action(action="arrange", code=code, version=0, order=hand[::-1]))
    assert (
        process(guest, Action(action="open", code=code, version=0))["hand"]
        == hand[::-1]
    )
    c = hand[0]
    nxt = process(guest, Action(action="play", code=code, version=0, moves=[(c, c)]))
    assert not nxt["hand"] and nxt["me"] == 1
    with pytest.raises(ValueError, match="Buka kartu"):
        process(guest, Action(action="hint", code=code, version=1))
    with pytest.raises(ValueError):
        process(guest, Action(action="open", code=code, version=0))
    a, b = ("a", "Ana"), ("b", "Bayu")
    code = process(a, Action(action="room", rules=Rules(players=2)))["code"]
    process(b, Action(action="join", code=code))
    with pytest.raises(ValueError):
        process(b, Action(action="stop", code=code))
    assert process(a, Action(action="stop", code=code))["stopped"]
    assert process(b, Action(action="read", code=code))["done"]
    assert not process(a, Action(action="list"))["ranking"]


@pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL khusus uji"
)
def test_waris_room(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["CAPSAH_TEST_DATABASE"])
    from app.main import Action, Rules
    from app.rooms import process

    a, b, c = [(secrets.token_hex(), name) for name in ("Ana", "Bayu", "Cici")]
    rules = Rules(players=3, waris=True, first=0, excluded=list(range(3, 54)))
    code = process(a, Action(action="room", rules=rules))["code"]
    process(b, Action(action="join", code=code))
    process(c, Action(action="join", code=code))
    for member in (a, b, c):
        process(member, Action(action="ready", code=code))
    card = process(a, Action(action="read", code=code))["hand"][0]
    process(a, Action(action="play", code=code, version=0, moves=[(card, card)]))
    process(b, Action(action="play", code=code, version=1))
    process(c, Action(action="play", code=code, version=2))
    assert process(a, Action(action="read", code=code))["waris"] == [1, 2]
    choose = Action(action="inherit", code=code, version=3, target=2)
    with pytest.raises(ValueError):
        process(b, choose)
    assert process(a, choose)["turn"] == 2
    with pytest.raises(ValueError):
        process(a, choose)
    assert process(c, Action(action="read", code=code))["round"] == 2


@pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL khusus uji"
)
def test_room_votes_are_private_and_versioned(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["CAPSAH_TEST_DATABASE"])
    from app.main import Action, Rules
    from app.rooms import process

    a, b, c = [(secrets.token_hex(), name) for name in ("Ari", "Beni", "Citra")]
    rules = Rules(players=3, first=0, excluded=list(range(9, 54)), offer_mode="auto")
    code = process(a, Action(action="room", rules=rules))["code"]
    process(b, Action(action="join", code=code))
    process(c, Action(action="join", code=code))
    for member in (a, b, c):
        process(member, Action(action="ready", code=code))

    def act(user, action, version=-1, **kwargs):
        return process(
            user, Action(code=code, action=action, version=version, **kwargs)
        )

    low, middle, high = act(a, "read")["hand"]
    act(a, "play_offer", 0, moves=[(high, high)])
    with pytest.raises(ValueError):
        act(b, "offer", 1, moves=[(low, low)])
    act(a, "offer", 1, moves=[(low, low)])
    snapshot = act(b, "read")
    assert snapshot["offer"]["card"] == [low, low]
    assert middle not in snapshot["hand"] and "hands" not in snapshot
    with pytest.raises(ValueError):
        act(b, "play", 2)
    assert snapshot["canVoteOffer"] and act(c, "read")["canVoteOffer"]
    with pytest.raises(ValueError):
        act(c, "accept", 1)
    assert act(c, "accept", 2)["offer"]["pending"] == [1]
    with pytest.raises(ValueError):
        act(c, "accept", 2)
    act(b, "accept", 2)
    final = act(a, "read")
    assert final["hand"] == [middle] and final["round"] == 2
    assert final["turn"] == 1 and final["top"]["moves"] == [[low, low]]


@pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL khusus uji"
)
def test_private_groups_and_chat(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["CAPSAH_TEST_DATABASE"])
    from app.main import Action, Rules
    from app.rooms import process

    a, b, c = [(secrets.token_hex(), n) for n in "ABC"]
    code = process(a, Action(action="room", rules=Rules(players=3, first=0)))["code"]

    def act(user, action, version=0, **fields):
        return process(
            user, Action(action=action, code=code, version=version, **fields)
        )

    act(b, "join")
    act(c, "join")
    card = act(a, "read")["hand"][0]
    act(a, "group", order=[card], group=2)
    assert act(a, "read")["groups"] == {str(card): 2}
    assert act(b, "read")["groups"] == {}
    with pytest.raises(ValueError):
        act(b, "group", order=[card], group=1)
    hand = act(a, "read")["hand"]
    with pytest.raises(ValueError):
        act(a, "arrange", order=hand[::-1], regroup=act(b, "read")["hand"], group=3)
    assert act(a, "read")["hand"] == hand
    moved = act(a, "arrange", order=hand[::-1], regroup=[card], group=3)
    assert moved["groups"] == {str(card): 3} and moved["hand"] == hand[::-1]
    act(b, "chat", message=" Halo ")
    act(a, "chat", sticker="🔥")
    snapshot = act(c, "read")
    assert [(m["player"], m["text"], m["sticker"]) for m in snapshot["chat"]] == [
        (1, "Halo", ""),
        (0, "", "🔥"),
    ]
    assert snapshot["version"] == 0
    with pytest.raises(ValueError):
        act(c, "chat", message="  ")
    for player in (a, b, c):
        act(player, "ready")
    assert not act(a, "play", moves=[(card, card)])["groups"]
    assert act(c, "skip", 1, target=1)["skip"] == [2]
    assert act(b, "play", 2)["round"] == 2

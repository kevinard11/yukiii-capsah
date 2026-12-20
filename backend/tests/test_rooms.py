"""Uji transaksi sungguhan di database uji terpisah dengan skema Alembic."""

import os
import secrets

import pytest


@pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL khusus uji"
)
def test_private_match(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["CAPSAH_TEST_DATABASE"])
    from app.main import Action, Rules
    from app.rooms import db, process, text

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

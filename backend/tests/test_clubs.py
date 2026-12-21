import os
import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

pytestmark = pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL uji"
)


def act(player, action, **kwargs):
    from app.main import Action
    from app.rooms import process

    return process(player, Action(action=action, **kwargs))


def players():
    return [(secrets.token_hex(), name) for name in "ABCDE"]


def test_club_permissions_scoring_and_deletion():
    a, b, c, d, e = players()
    club = act(a, "club_create", title="Komunitas")["clubs"][0]["code"]

    def add(member):
        result = act(member, "club_request", club=club)["clubs"][0]
        assert not result["joined"] and not result["members"]
        ticket = act(a, "list")["clubs"][0]["requests"][0]["ticket"]
        with pytest.raises(ValueError):
            act(member, "club_approve", club=club, ticket=ticket)
        act(a, "club_approve", club=club, ticket=ticket)

    for player in (b, c, d):
        add(player)
    with pytest.raises(ValueError):
        act(e, "room", club=club)
    code = act(
        a,
        "room",
        club=club,
        rules={"players": 4, "first": 0, "excluded": list(range(4, 54))},
    )["code"]
    with pytest.raises(ValueError):
        act(e, "join", code=code)
    for player in (b, c, d):
        act(player, "join", code=code)
    with pytest.raises(ValueError):
        act(a, "club_delete", club=club)
    add(e)
    for player in (a, b, c, d):
        act(player, "ready", code=code)
    for version, player in enumerate((a, b, c, d, b, c, d, c)):
        card = act(player, "read", code=code)["hand"][0]
        result = act(
            player,
            "play",
            code=code,
            version=version,
            moves=[(card, card)] if version in (0, 4, 7) else [],
        )
    assert result["done"]
    assert not any(row["name"] == "A" for row in act(a, "list")["ranking"])
    for _ in range(2):
        act(a, "read", code=code)
        scores = {m["name"]: m["score"] for m in act(b, "list")["clubs"][0]["members"]}
        assert scores == {"A": 4, "B": 2, "C": 0, "D": -1, "E": 0}
    with pytest.raises(ValueError):
        act(b, "club_delete", club=club)
    act(a, "club_delete", club=club)
    assert not act(b, "list")["clubs"]


def test_open_rooms_for_approved_members_only():
    owner, host, member, pending, outsider = players()
    club = act(owner, "club_create", title="Klub")["clubs"][0]["code"]
    for user in (host, member, pending):
        act(user, "club_request", club=club)
        if user != pending:
            ticket = act(owner, "club_list")["clubs"][0]["requests"][0]["ticket"]
            act(owner, "club_approve", club=club, ticket=ticket)

    def rooms(user):
        return act(user, "club_list")["clubs"][0]["rooms"]

    code = act(host, "room", club=club, rules={"players": 2})["code"]
    other = act(owner, "room", club=club)["code"]
    public = act(host, "room")["code"]
    history = {item["code"]: item["clubTitle"] for item in act(host, "list")["games"]}
    assert history[public] is None and history[code] == "Klub"
    assert {r["code"] for r in rooms(member)} == {code, other}
    assert not rooms(pending) and not act(outsider, "club_list")["clubs"]
    with pytest.raises(ValueError):
        act(pending, "join", code=code)
    assert next(r for r in rooms(host) if r["code"] == code)["seated"]
    info = next(r for r in rooms(member) if r["code"] == code)
    assert info["host"] == host[1] and info["occupied"] == 1 and info["capacity"] == 2
    # Dua anggota melihat kursi kosong yang sama sebelum salah satunya masuk.
    start = Barrier(2)

    def try_join(user):
        start.wait(timeout=5)
        try:
            return bool(act(user, "join", code=code)["preparing"])
        except ValueError as exc:
            assert "penuh" in str(exc)
            return False

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(try_join, [member, owner])) == [False, True]
    assert len(act(host, "read", code=code)["names"]) == 2
    act(owner, "stop", code=other)
    assert not rooms(member)


def test_kick_anonymous_unanimous_and_one_per_opponent():
    a, b, c, d, _ = players()
    code = act(a, "room", rules={"players": 4, "first": 0})["code"]
    for player in (b, c, d):
        act(player, "join", code=code)
    for player in (a, b, c, d):
        act(player, "ready", code=code)

    def vote(player, version, agree):
        return act(player, "vote", code=code, version=version, agree=agree)

    act(b, "kick", code=code, version=0, target=0)
    with pytest.raises(ValueError):
        vote(a, 0, True)
    assert "vote" in vote(c, 0, True)
    with pytest.raises(ValueError):
        vote(c, 0, True)
    assert "vote" not in vote(d, 0, False)
    with pytest.raises(ValueError):
        act(b, "kick", code=code, version=1, target=0)
    act(c, "kick", code=code, version=1, target=0)
    vote(d, 1, True)
    result = vote(b, 1, True)
    assert result["turn"] == 1 and result["owner"] and result["counts"][0] == 0
    assert result["results"][0].startswith("Pecundang")
    assert act(a, "read", code=code)["removed"]
    with pytest.raises(ValueError):
        act(a, "chat", code=code, message="sudah keluar")

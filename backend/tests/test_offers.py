"""Aturan penawaran dan giliran saat menunggu keputusan."""

import pytest

from app.engine.game import auto_turn, create, offer_action, play, repair_offer, view


def table(mode="auto"):
    rules = {
        "level": "medium",
        "decks": 1,
        "excluded": [],
        "auto": True,
        "first": 0,
        "seconds": 0,
        "left": False,
        "shuffle": False,
        "bomb": True,
        "no_two": True,
        "offer_mode": mode,
    }
    g = create(rules, ["Ari", "Beni", "Citra", "Dian"], 4)
    g["hands"] = [[40, 0, 48], [4, 1], [6, 8], [12, 9]]
    return g


@pytest.mark.parametrize("mode", ["auto", "show"])
def test_unanimous(mode):
    g = table(mode)
    play(g, 0, [(40, 40)], propose=True)
    assert g["turn"] == 0 and g["offer"]["card"] is None
    offer_action(g, 0, "offer", [(0, 0)])
    assert view(g, 1)["offer"]["card"] == [0, 0]
    assert "hands" not in view(g, 1)
    for p in (1, 2, 3):
        assert g["turn"] == p and g["round"] == 1
        offer_action(g, p, "accept")
    assert "offer" not in g and g["round"] == 2 and not g["skip"]
    assert [e["skipped"] for e in g["history"] if "skipped" in e] == [[1, 2, 3]]
    played = [c for e in g["history"] for c, _ in e["moves"]]
    if mode == "auto":
        assert g["turn"] == 1 and g["hands"][0] == [48]
        assert g["top"]["moves"] == [[0, 0]] and played == [40, 0]
    else:
        assert g["turn"] == 0 and g["hands"][0] == [0, 48]
        assert not g["top"] and played == [40]
        play(g, 0, [(48, 48)])


def test_rejection_restores_original_turn():
    g = table()
    play(g, 0, [(0, 0)])
    play(g, 1, [])
    play(g, 2, [(8, 8)], propose=True)
    assert g["offer"]["pending"] == [3, 0]
    offer_action(g, 2, "offer", [(6, 6)])
    offer_action(g, 3, "accept")
    assert g["offer"]["pending"] == [0] and g["round"] == 1
    with pytest.raises(ValueError):
        offer_action(g, 3, "accept")
    offer_action(g, 0, "reject")
    assert g["turn"] == 3 and g["skip"] == [1] and g["round"] == 1
    assert g["hands"][2] == [6] and g["top"]["player"] == 2
    play(g, 3, [(12, 12)])


@pytest.mark.parametrize("mode", ["auto", "show"])
@pytest.mark.parametrize("last", ["reject", "accept"])
def test_skipped_players_cannot_vote(mode, last):
    g = table(mode)
    play(g, 0, [(0, 0)])
    play(g, 1, [])
    play(g, 2, [])
    play(g, 3, [(12, 12)], propose=True)
    offer_action(g, 3, "offer", [(9, 9)])
    assert g["offer"]["pending"] == [0]
    for skipped in (1, 2):
        for choice in ("accept", "reject"):
            with pytest.raises(ValueError):
                offer_action(g, skipped, choice)
    offer_action(g, 0, last)
    assert "offer" not in g
    if last == "reject":
        assert g["round"] == 1 and g["turn"] == 0 and g["skip"] == [1, 2]
        assert g["hands"][3] == [9]
    else:
        assert g["round"] == 2 and not g["skip"]


def test_cannot_vote_early_or_offer_foreign_card():
    g = table()
    play(g, 0, [(40, 40)], propose=True)
    for invalid in ([], [(40, 40)], [(4, 4)], [(0, 3)], [(0, 0), (48, 48)]):
        with pytest.raises(ValueError):
            offer_action(g, 0, "offer", invalid)
    with pytest.raises(ValueError):
        offer_action(g, 0, "accept")
    offer_action(g, 0, "offer", [(0, 0)])
    with pytest.raises(ValueError):
        play(g, 1, [])
    with pytest.raises(ValueError):
        offer_action(g, 0, "accept")
    with pytest.raises(ValueError):
        offer_action(g, 1, "cancel_offer")
    assert g["offer"]["pending"] == [1, 2, 3]


def test_cancel_and_timeouts():
    g = table()
    play(g, 0, [(40, 40)], propose=True)
    g.update(since=0, deadline=1)
    assert auto_turn(g) and g["turn"] == 1 and "offer" not in g
    g = table()
    play(g, 0, [(40, 40)], propose=True)
    offer_action(g, 0, "offer", [(0, 0)])
    g.update(since=0, deadline=1)
    assert auto_turn(g) and g["turn"] == 1 and not g["skip"] and "offer" not in g


def test_no_two_and_joker():
    g = table()
    g["hands"][0] = [40, 48]
    play(g, 0, [(40, 40)], propose=True)
    with pytest.raises(ValueError):
        offer_action(g, 0, "offer", [(48, 48)])
    offer_action(g, 0, "cancel_offer")
    assert g["turn"] == 1
    g = table()
    g["hands"][0] = [40, 52]
    g["rules"]["waris"] = True
    play(g, 0, [(40, 40)], propose=True)
    offer_action(g, 0, "offer", [(52, 3)])
    for p in (1, 2, 3):
        offer_action(g, p, "accept")
    assert g["finish"] == [0] and g["top"]["moves"] == [[52, 3]]
    for p in (1, 2, 3):
        play(g, p, [])
    assert g["waris"] == [1, 2, 3]


def test_bomb_has_priority_and_bot_votes():
    g = table()
    g["hands"][1] = [4, 5, 6, 7]
    g["hands"][2] = [49, 8]
    play(g, 0, [(0, 0)])
    play(g, 1, [])
    play(g, 2, [(49, 49)], propose=True)
    assert g["reactions"] == [1] and not g.get("offer")
    play(g, 1, [(i, i) for i in range(4, 8)])
    assert g["charity"]
    g = table()
    g["humans"] = 1
    play(g, 0, [(40, 40)], propose=True)
    offer_action(g, 0, "offer", [(0, 0)])
    for _ in range(3):
        g["since"] = 0
        assert auto_turn(g)
    assert g["round"] == 2


@pytest.mark.parametrize("choice", ["accept", "reject"])
def test_old_offer_skipped_seat_cannot_answer(choice):
    g = table()
    play(g, 0, [(0, 0)])
    play(g, 1, [])
    play(g, 2, [(8, 8)], propose=True)
    offer_action(g, 2, "offer", [(6, 6)])
    g["offer"]["pending"] = [1, 3, 0]
    g["turn"] = 1
    assert not view(g, 1)["canVoteOffer"]
    with pytest.raises(ValueError):
        offer_action(g, 1, choice)
    assert repair_offer(g) and g["turn"] == 3
    assert [p for p in range(4) if view(g, p)["canVoteOffer"]] == [0, 3]
    offer_action(g, 3, "accept")
    assert [p for p in range(4) if view(g, p)["canVoteOffer"]] == [0]
    g["offer"]["pending"].append(1)
    offer_action(g, 0, "accept")
    assert repair_offer(g) and g["round"] == 2 and "offer" not in g
    assert not repair_offer(g)


def test_parallel_offer_preserves_deadline_and_allows_immediate_rejection():
    g = table()
    g["rules"]["seconds"] = 30
    play(g, 0, [(40, 40)], propose=True)
    offer_action(g, 0, "offer", [(0, 0)])
    deadline = g["deadline"]
    offer_action(g, 3, "accept")
    assert g["deadline"] == deadline and g["offer"]["pending"] == [1, 2]
    offer_action(g, 2, "reject")
    assert "offer" not in g and g["turn"] == 1 and not g["skip"]

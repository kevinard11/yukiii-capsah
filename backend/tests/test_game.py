import functools
import operator

import pytest

from app.engine.cards import classify, validate
from app.engine.game import create, hint, play, view

RULES = {
    "players": 4,
    "decks": 1,
    "auto": True,
    "first": 0,
    "excluded": [],
    "seconds": 0,
    "shuffle": False,
    "left": False,
    "bomb": True,
    "charity": True,
    "no_two": True,
    "level": "medium",
}


@pytest.mark.parametrize(
    "faces,kind",
    [
        ([0], 1),
        ([4, 4], 2),
        ([1, 2, 3], 3),
        ([48, 1, 6, 11, 12], 10),
        ([0, 4, 12, 20, 24], 20),
        ([0, 0, 1, 6, 6], 30),
        ([28, 32, 36, 40, 44], 40),
        ([0, 0, 0, 0, 4], 50),
        ([4, 5, 6, 7], 60),
        ([31, 35, 39, 43, 47], 70),
    ],
)
def test_types(faces, kind):
    assert classify(faces, kind >= 60)[0] == kind


def test_invalid():
    for faces in ([32, 36, 40, 44, 49], [4, 4, 5, 6], [1, 2, 3, 4], [4, 5, 6, 7]):
        with pytest.raises(ValueError):
            classify(faces)
    for moves in [[(0, 0), (0, 0)], [(0, 1)], [(1, 1)], [(52, 51)]]:
        with pytest.raises(ValueError):
            validate([52] if moves[0][0] == 52 else [0], moves, None, RULES)
    assert validate([48, 49], [(48, 48), (49, 49)], None, RULES) == [2, 12, 1]


def test_round():
    g = create(RULES, list("abcd"), 1)
    g["hands"] = [[0, 5], [1, 4], [8, 12], [10, 11]]
    play(g, 0, [(0, 0)])
    play(g, 1, [])
    play(g, 2, [(8, 8)])
    play(g, 3, [])
    assert g["turn"] == 0
    play(g, 0, [])
    assert g["round"] == 2 and g["turn"] == 2 and not g["skip"]
    assert "hands" not in view(g, 1) and view(g, 1)["hand"] == [1, 4]


def test_bomb():
    g = create(RULES, list("abcd"), 1)
    g["hands"] = [[52, 1], [4, 5, 6, 53, 10], [8], [12]]
    play(g, 0, [(52, 48)])
    play(g, 1, [(4, 4), (5, 5), (6, 6), (53, 7)])
    assert g["charity"] and g["turn"] == 2 and g["results"][0] == "Pecundang · BOM"
    assert g["history"][1]["key"][0] == 60
    assert g["finish"] == [1] and g["hands"][1] == []
    play(g, 2, [(8, 8)])
    assert g["done"] and g["finish"] == [1, 2] and g["results"][3] == "Pecundang"


@pytest.mark.parametrize("players,decks", [(2, 1), (4, 1), (5, 3), (10, 3), (2, 3)])
def test_bot_completion(players, decks):
    g = create(dict(RULES, decks=decks), list(range(players)), 0)
    assert (
        len(set(functools.reduce(operator.iadd, g["hands"], [])))
        == 54 * decks // players * players
    )
    for _ in range(1800):
        if g["done"]:
            return
        p = g["turn"]
        if g["duel"]:
            play(g, p, [], int("secret_sign" in g))
        else:
            play(
                g,
                p,
                hint(
                    g["hands"][p],
                    g["top"],
                    g["rules"],
                    bomb_only=bool(g.get("reactions")),
                ),
            )
    pytest.fail("Meja tidak selesai")


def test_duel_secret():
    g = create(dict(RULES, decks=2), list("abcd"), 4)
    g["hands"] = [[0, 5], [54, 4], [8, 12], [10, 11]]
    play(g, 0, [(0, 0)])
    play(g, 1, [(54, 0)])
    play(g, 2, [])
    play(g, 3, [])
    play(g, 0, [], 0)
    assert "secret_sign" not in view(g, 1)
    play(g, 1, [], 1)
    assert g["turn"] == 0 and g["round"] == 2


def test_direction_seats_and_manual_exclusions():
    g = create(dict(RULES, left=True, seats=[1, 0, 2, 3]), list("abcd"), 4)
    g["hands"][0] = [1, 2]
    play(g, 0, [(1, 1)])
    assert g["turn"] == 1
    with pytest.raises(ValueError):
        create(dict(RULES, auto=False), list("abcd"), 1)
    with pytest.raises(ValueError):
        create(dict(RULES, first=-1, excluded=[0, 1, 2, 3]), list("abcd"), 1)


def test_royal_bomb_and_forbidden_targets():
    royal = [(i, i) for i in [31, 35, 39, 43, 47]]
    hand = [i for i, _ in royal]
    assert (
        validate(hand, royal, {"key": [1, 12, 0], "moves": [(48, 48)]}, RULES)[0] == 70
    )
    for target in ([(48, 48), (49, 49)], [(48, 48), (49, 49), (50, 50)]):
        with pytest.raises(ValueError):
            validate(hand, royal, {"key": [len(target), 12, 1], "moves": target}, RULES)


def test_timer_and_stale_turn():
    from app.engine.game import auto_turn

    g = create(dict(RULES, seconds=15), list("ab"), 2)
    with pytest.raises(ValueError):
        play(g, 1, [])
    assert not auto_turn(g)
    g["since"] = 0
    g["deadline"] = 1
    assert auto_turn(g)
    assert g["turn"] == 1


def test_skip_can_bomb_or_decline():
    for decline in (True, False):
        g = create(RULES, list("abcd"), 4)
        g["hands"] = [[0, 2], [4, 5, 6, 7, 51], [48, 12], [10, 11]]
        play(g, 0, [(0, 0)])
        play(g, 1, [])
        play(g, 2, [(48, 48)])
        assert g["turn"] == 1 and view(g, 1)["bombOnly"]
        with pytest.raises(ValueError):
            play(g, 1, [(51, 51)])
        if decline:
            play(g, 1, [])
            assert g["turn"] == 3 and 1 in g["skip"]
        else:
            play(g, 1, [(c, c) for c in range(4, 8)])
            assert g["finish"] == [1] and g["charity"] and g["turn"] == 3
            assert not g["hands"][1] and not g["hands"][2]


def test_discard_and_hints():
    g = create(dict(RULES, decks=3, auto=False, excluded=[0, 54]), list("abcde"), 5)
    assert all(len(h) == 32 for h in g["hands"])
    assert {c for h in g["hands"] for c in h} == set(range(162)) - {0, 54}
    assert hint([0, 5, 9], None, RULES, 1) != hint([0, 5, 9], None, RULES, 0)


@pytest.mark.parametrize("enabled", [False, True])
def test_waris_waits_for_last_pass(enabled):
    from app.engine.game import inherit

    g = create(dict(RULES, waris=enabled), list("abcd"), 4)
    g["hands"] = [[40], [1], [2], [3]]
    play(g, 0, [(40, 40)])
    play(g, 1, [])
    play(g, 2, [])
    assert not g.get("waris") and g["turn"] == 3
    play(g, 3, [])
    if not enabled:
        assert g["turn"] == 1 and g["round"] == 2
        return
    assert g["waris"] == [1, 2, 3] and g["turn"] == 0 and g["round"] == 1
    with pytest.raises(ValueError):
        play(g, 0, [])
    for p, target in [(1, 3), (0, 0), (0, 4), (0, None)]:
        with pytest.raises(ValueError):
            inherit(g, p, target)
    inherit(g, 0, 3)
    assert g["turn"] == 3 and g["round"] == 2 and g["finish"] == [0]
    assert not g["top"] and not g["skip"] and not g["waris"]
    assert g["history"][-1]["target"] == 3 and g["history"][-1]["round"] == 1
    play(g, 3, [(3, 3)])


def test_waris_overruled_and_game_over():
    g = create(dict(RULES, waris=True), list("abcd"), 4)
    g["hands"] = [[0], [4, 5], [2], [3]]
    play(g, 0, [(0, 0)])
    play(g, 1, [(4, 4)])
    play(g, 2, [])
    play(g, 3, [])
    assert not g["waris"] and g["turn"] == 1
    play(g, 1, [(5, 5)])
    play(g, 2, [])
    play(g, 3, [])
    assert g["waris"] == [2, 3]
    from app.engine.game import inherit

    inherit(g, 1, 2)
    play(g, 2, [(2, 2)])
    assert g["done"] and not g["waris"]


@pytest.mark.parametrize("humans", [0, 3])
def test_waris_bot_or_timeout(humans):
    from app.engine.game import auto_turn

    g = create(dict(RULES, waris=True, left=True, seconds=15), list("abc"), humans)
    g["hands"] = [[40], [1], [2]]
    play(g, 0, [(40, 40)])
    play(g, 2, [])
    play(g, 1, [])
    assert g["waris"] == [2, 1]
    g.update(since=0, deadline=1)
    assert auto_turn(g) and g["turn"] == 2 and g["round"] == 2


def test_waris_waits_for_duel():
    g = create(dict(RULES, decks=2, waris=True), list("abcd"), 4)
    g["hands"] = [[0], [54], [8], [9]]
    play(g, 0, [(0, 0)])
    play(g, 1, [(54, 0)])
    play(g, 2, [])
    play(g, 3, [])
    assert g["duel"] and not g.get("waris")
    play(g, 0, [], 0)
    play(g, 1, [], 1)
    assert g["turn"] == 0 and g["waris"] == [2, 3] and not g["duel"]


@pytest.mark.parametrize(
    "players,decks,excluded,expected",
    [
        (4, 1, [], [52, 52]),
        (8, 1, [], [52, 52, 51, 50, 49, 48]),
        (8, 1, [52, 53, 51], [50, 49, 48]),
        (10, 2, [], [52, 52, 52, 52, 51, 51, 50, 50]),
        (3, 1, [], []),
    ],
)
def test_highest_discards(players, decks, excluded, expected):
    g = create(dict(RULES, decks=decks, excluded=excluded), list(range(players)), players)
    assert [min(c % 54, 52) for c in g["discarded"]] == expected
    all_cards = g["discarded"] + excluded + [card for hand in g["hands"] for card in hand]
    assert sorted(all_cards) == list(range(decks * 54))

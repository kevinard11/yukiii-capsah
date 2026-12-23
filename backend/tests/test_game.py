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
                    raise_only=p in g["leaders"],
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
    for seat in (0, 1):
        assert not g["duel"] and g["turn"] == seat
        play(g, seat, [])
    assert g["duel"] == [0, 1]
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
    g = create(
        dict(RULES, decks=decks, excluded=excluded), list(range(players)), players
    )
    assert [min(c % 54, 52) for c in g["discarded"]] == expected
    all_cards = (
        g["discarded"] + excluded + [card for hand in g["hands"] for card in hand]
    )
    assert sorted(all_cards) == list(range(decks * 54))


def test_preparation_deadline(monkeypatch):
    from app.engine import game

    now = 100
    monkeypatch.setattr(game.time, "time", lambda: now)
    g = create({**RULES, "seconds": 15}, list("abcd"), 1)
    game.prepare(g)
    assert g["preparing"] == 160 and g["deadline"] is None
    now = 159
    assert not game.auto_turn(g)
    now = 160
    assert game.auto_turn(g) and not g.get("preparing")
    assert g["deadline"] == 175 and not g["history"]


def test_full_house_numeric_and_play_order():
    assert classify([0, 1, 2, 8, 9]) > classify([1, 2, 3, 6, 7])
    assert classify([4, 5, 6, 0, 1]) > classify([1, 2, 3, 48, 49])
    g = create(RULES, list("abcd"), 4)
    g["hands"][0] = [52, 1, 6, 11, 12, 18]
    play(g, 0, [(12, 12), (11, 11), (52, 48), (1, 1), (6, 6)])
    assert [f for _, f in g["top"]["moves"]] == [48, 1, 6, 11, 12]
    assert g["history"][-1] == g["top"]


def test_skip_before_turn_keeps_clock_and_resets_next_round():
    from app.engine.game import skip_early

    g = create({**RULES, "seconds": 15}, list("abcd"), 4)
    g["hands"] = [[0, 1], [2, 3], [4, 5], [6, 7]]
    with pytest.raises(ValueError):
        skip_early(g, 2)
    play(g, 0, [(0, 0)])
    deadline = g["deadline"]
    skip_early(g, 2)
    assert g["deadline"] == deadline and g["turn"] == 1
    for p in (0, 1, 2):
        with pytest.raises(ValueError):
            skip_early(g, p)
    play(g, 1, [])
    assert g["turn"] == 3
    play(g, 3, [])
    assert not g["skip"] and g["round"] == 2


def test_bomb_preserves_three_previous_winners():
    g = create({**RULES, "players": 7, "no_two": False}, list("abcdefg"), 7)
    g.update(hands=[[], [], [], [48], [4, 5, 6, 7], [8], [9]], finish=[0, 1, 2], turn=3)
    play(g, 3, [(48, 48)])
    play(g, 4, [(c, c) for c in (7, 6, 5, 4)])
    assert g["finish"] == [0, 1, 2, 4] and g["turn"] == 5 and g["charity"]
    assert g["results"][3] == "Pecundang · BOM"


def test_chained_bombs_and_inheritance():
    from app.clubs import points_for
    from app.engine.game import inherit

    g = create(dict(RULES, players=7, waris=True), list("abcdefg"), 7)
    g.update(
        hands=[[], [48, 49], [0, 1, 2, 3], [4, 5, 6, 7], [8, 9, 10, 11], [12], [13]],
        finish=[0],
        turn=1,
    )
    play(g, 1, [(48, 48)])
    for seat in (2, 3, 4):
        assert g["finish"] == [0] and not g.get("waris")
        play(g, seat, [(c, c) for c in g["hands"][seat]])
    assert g["bombVictims"] == [1, 2, 3] and g["finish"] == [0, 4]
    assert g["turn"] == 4 and g["waris"] == [5, 6]
    inherit(g, 4, 6)
    play(g, 6, [(13, 13)])
    assert g["done"] and g["finish"] == [0, 4, 6]
    assert [points_for(g, p) for p in range(7)] == [4, 0, 0, -1, 2, 0, 0]


def test_strictly_higher_bomb_and_decline():
    g = create(RULES, list("abcd"), 4)
    g["hands"] = [[48, 49], [4, 5, 6, 7], [0, 1, 2, 3, 8, 9, 10, 11], [12]]
    play(g, 0, [(48, 48)])
    play(g, 1, [(c, c) for c in range(4, 8)])
    assert g["turn"] == 2 and view(g, 2)["bombOnly"]
    with pytest.raises(ValueError, match="lebih besar"):
        play(g, 2, [(c, c) for c in range(4)])
    with pytest.raises(ValueError, match="lebih besar"):
        validate([58, 59, 60, 61], [(c + 54, c) for c in range(4, 8)], g["top"], RULES)
    royal = [31, 35, 39, 43, 47]
    assert validate(royal, [(c, c) for c in royal], g["top"], RULES)[0] == 70
    play(g, 2, [])
    assert g["finish"] == [1] and g["turn"] == 2 and not g.get("waris")


def test_vote_timeout_and_privacy():
    from app.engine import voting
    from app.engine.game import auto_turn

    g = create(dict(RULES, seconds=30), list("abcd"), 4)
    voting.propose(g, 0, 2)
    assert not g["deadline"] and not auto_turn(g)
    assert not voting.cast(g, 1, True)
    for p in range(4):
        snapshot = view(g, p)
        assert not {"proposals", "ballot", "pending"} & snapshot.keys()
        assert set(snapshot["vote"]) == {"target", "until", "eligible"}
    g["ballot"]["until"] = 0
    assert auto_turn(g) and g["deadline"] and g["hands"][2]
    assert 2 not in voting.targets(g, 0) and 2 in voting.targets(g, 1)


@pytest.mark.parametrize("cards", [[0, 1], [0, 1, 2], [0, 5, 10, 15, 16]])
def test_short_hands_skip_before_offer(cards):
    g = create(RULES, list("abcd"), 4)
    n = len(cards)
    g["hands"] = [cards + [40], list(range(20, 19 + n)), list(range(28, 28 + n)), [44]]
    play(g, 0, [(c, c) for c in cards], propose=True)
    assert g["skip"] == [1, 3]
    assert g["history"][-1]["autoSkipped"] == [1, 3]
    assert g["offer"]["pending"] == [2]


def test_short_hands_skip_on_reply_and_reset():
    g = create(RULES, list("abcd"), 4)
    g["hands"] = [[0, 1, 2], [6], [8, 9, 10], [12]]
    play(g, 0, [(0, 0), (1, 1)])
    assert g["turn"] == 2 and g["skip"] == [1, 3]
    play(g, 2, [(8, 8), (9, 9)])
    assert g["history"][-1]["autoSkipped"] == [0]
    assert g["turn"] == 2 and not g["skip"] and g["round"] == 2


def test_short_hands_trigger_waris():
    g = create(dict(RULES, waris=True), list("abcd"), 4)
    g["hands"] = [[0, 1], [6], [8], [12]]
    play(g, 0, [(0, 0), (1, 1)])
    assert g["waris"] == [1, 2, 3] and g["turn"] == 0


def test_random_discard_preserves_opener_and_manual_exclusions(monkeypatch):
    from app.engine.game import rng

    # Acakan pertama membuang satu-satunya 3. Kedua menyisakan 3 untuk pembuka.
    orders = iter([[0, 4, 5, 6, 52], [4, 0, 5, 6, 52]])
    monkeypatch.setattr(
        rng, "shuffle", lambda cards: cards.__setitem__(slice(None), next(orders))
    )
    excluded = sorted(set(range(54)) - {0, 4, 5, 6, 52})
    g = create(
        dict(RULES, random_discard=True, first=-1, excluded=excluded), list("abcd"), 4
    )
    assert g["discarded"] == [4]
    assert g["hands"][g["turn"]] == [0]
    assert sorted(c for hand in g["hands"] for c in hand) == [0, 5, 6, 52]


def test_higher_play_cancels_pending_tie():
    g = create(dict(RULES, decks=2), list("abcd"), 4)
    g["hands"] = [[0, 5], [54, 4], [8, 12], [10, 11]]
    play(g, 0, [(0, 0)])
    play(g, 1, [(54, 0)])
    assert not g["duel"] and g["turn"] == 2
    with pytest.raises(ValueError, match="sebelum suit"):
        play(g, 2, [], sign=0)
    play(g, 2, [(8, 8)])
    assert g["leaders"] == [2]
    for seat in (3, 0, 1):
        assert not g["duel"]
        play(g, seat, [])
    assert not g["duel"] and g["turn"] == 2 and g["round"] == 2


def test_private_bomb_and_hidden_decline():
    g = create(RULES, list("abcd"), 4)
    g["hands"] = [[0, 2], [4, 5, 6, 7], [48, 12], [8, 9, 10, 11]]
    play(g, 0, [(0, 0)])
    play(g, 1, [])
    play(g, 2, [(48, 48)])
    assert view(g, 1)["bombOnly"]
    for seat in (0, 2, 3):
        snapshot = view(g, seat)
        assert snapshot["turn"] == -1 and "reactions" not in snapshot
        assert not snapshot["bombOnly"] and not snapshot["bombHint"]
    g["local"] = True
    assert not view(g, 1)["bombOnly"] and view(g, 1, True)["bombOnly"]
    play(g, 1, [])
    assert not view(g, 3)["bombHint"]
    assert len(view(g, 3, True)["bombHint"]) == 4
    g["local"] = False
    assert len(view(g, 3)["bombHint"]) == 4
    assert not view(g, 2)["bombHint"]
    assert view(g, 2)["history"] == snapshot["history"]
    assert view(g, 2)["version"] == len(g["history"])


@pytest.mark.parametrize("raiser", [0, 1, None])
def test_last_two_can_raise_before_duel(raiser):
    g = create(dict(RULES, decks=3), ["A", "B"], 2)
    g["hands"] = [[0, 108, 4], [54, 8, 12]]
    play(g, 0, [(0, 0)])
    play(g, 1, [(54, 0)])
    with pytest.raises(ValueError, match="Naikkan"):
        play(g, 0, [(108, 0)])
    assert hint(g["hands"][0], g["top"], g["rules"], raise_only=True) == [(4, 4)]
    for p in (0, 1):
        assert g["turn"] == p and view(g, p)["raiseOnly"]
        assert not g["duel"]
        if p == raiser:
            card = 4 if p == 0 else 8
            play(g, p, [(card, card)])
            assert not g["duel"]
            if p == 0:
                assert g["turn"] == 1
                play(g, 1, [])
            assert g["turn"] == p and g["round"] == 2
            return
        play(g, p, [])
    assert g["duel"] == [0, 1]


def test_mixed_physical_and_personal_decks():
    g = create(dict(RULES, decks=3), ["A", "B"], 2)
    g["hands"] = [[0, 54, 110, 8], [5, 7]]
    g["groups"] = {"0": {"0": 1, "54": 2}}
    play(g, 0, [(0, 0), (54, 0), (110, 2)])
    assert g["hands"][0] == [8] and g["round"] == 2


@pytest.mark.parametrize("action", ["skip", "auto", None])
def test_timeout_with_legal_reply(action):
    from app.engine.game import auto_turn

    rules = dict(RULES, seconds=15)
    if action is not None:
        rules["timeout_action"] = action
    g = create(rules, list("abc"), 3)
    g["hands"] = [[0, 4], [8, 12], [16, 20]]
    play(g, 0, [(0, 0)])
    assert not auto_turn(g)
    g.update(since=0, deadline=1)
    assert auto_turn(g) and g["turn"] == 2
    if action == "skip":
        assert g["skip"] == [1] and g["hands"][1] == [8, 12]
        play(g, 2, [])
        assert g["round"] == 2 and g["turn"] == 0
    else:
        assert len(g["hands"][1]) == 1 and g["top"]["player"] == 1


def test_default_timeout_passes_opening_in_seat_order():
    from app.engine.game import auto_turn
    from app.main import Rules

    rules = Rules(players=3, seconds=15, left=True, first=0).model_dump()
    assert rules["timeout_action"] == "skip"
    g = create(rules, list("abc"), 3)
    g["hands"] = [[0, 4], [8, 12], [16, 20]]
    for expected in [2, 1, 0]:
        g.update(since=0, deadline=1)
        assert auto_turn(g) and g["turn"] == expected
        assert not g["top"] and not g["skip"] and g["round"] == 1
        assert not auto_turn(g)
    assert g["hands"] == [[0, 4], [8, 12], [16, 20]]
    assert len(g["history"]) == 3


def test_skip_timeout_keeps_bot_playing_and_blocked_two_rule():
    from app.engine.game import auto_turn

    g = create(dict(RULES, seconds=15, timeout_action="skip"), list("abc"), 1)
    g["hands"] = [[48], [8, 12], [16, 20]]
    g.update(since=0, deadline=1)
    assert auto_turn(g) and g["results"][0] == "Gagal tutup dengan 2"
    g["since"] = 0
    assert auto_turn(g) and g["top"]["player"] == 1

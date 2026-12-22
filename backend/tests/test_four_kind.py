import pytest

from app.engine.cards import validate
from app.engine.game import create, hint, play, view

TWO = {"key": [1, 12, 3], "moves": [(51, 51)]}
RULES = {
    "bomb": True,
    "no_two": True,
    "royal_bomb": False,
    "level": "medium",
    "decks": 2,
}
ROYAL = [31, 35, 39, 43, 47]


def moves(cards):
    return [(c, c % 54) for c in cards]


@pytest.mark.parametrize("extra", [2, 103])
def test_repeated_suits_and_same_rank_kicker(extra):
    hand = [50, 104, 48, 49, extra]
    assert validate(hand, moves(hand), None, RULES) == [50, 12, 2]
    top = {"key": [50, 11, 3], "moves": moves([44, 45, 46, 47, 0])}
    assert validate(hand, hint(hand, top, RULES), top, RULES) == [50, 12, 2]
    assert not hint(hand, TWO, RULES, bomb_only=True)
    for cards in [hand, hand[:4]]:
        with pytest.raises(ValueError):
            validate(hand, moves(cards), TWO, RULES)


@pytest.mark.parametrize("royal", [True, False])
def test_bomb_options(royal):
    rules = dict(RULES, royal_bomb=royal)
    four = [4, 5, 6, 7]
    assert validate(four, moves(four), TWO, rules) == [60, 1]
    assert validate(ROYAL, moves(ROYAL), None, rules)[0] == 40
    for top in [TWO, {"key": [60, 1], "moves": moves(four)}]:
        assert bool(hint(ROYAL, top, rules, bomb_only=True)) == royal
        if royal:
            assert validate(ROYAL, moves(ROYAL), top, rules)[0] == 70
        else:
            with pytest.raises(ValueError):
                validate(ROYAL, moves(ROYAL), top, rules)


@pytest.mark.parametrize(
    "hand,enabled,react",
    [([4, 5, 6, 7], False, True), (ROYAL, False, False), (ROYAL, True, True)],
)
def test_skipped_player_reaction(hand, enabled, react):
    rules = dict(
        RULES,
        first=0,
        royal_bomb=enabled,
        excluded=[],
        auto=True,
        left=False,
        shuffle=False,
        seconds=0,
        charity=True,
    )
    g = create(rules, list("abcd"), 4)
    g["hands"] = [[0, 2], hand.copy(), [51, 12], [10, 11]]
    play(g, 0, moves([0]))
    play(g, 1, [])
    play(g, 2, TWO["moves"])
    assert view(g, 1)["bombOnly"] == react
    if react:
        play(g, 1, moves(hand))
        assert g["finish"] == [1]


@pytest.mark.parametrize("hand", [[4, 5, 6, 7], ROYAL])
def test_disabled_bombs_override_royal(hand):
    rules = dict(RULES, bomb=False, royal_bomb=True)
    assert not hint(hand, TWO, rules, bomb_only=True)
    with pytest.raises(ValueError):
        validate(hand, moves(hand), TWO, rules)
    if hand == ROYAL:
        assert validate(hand, moves(hand), None, rules)[0] == 40

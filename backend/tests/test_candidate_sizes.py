"""Filter ukuran tidak boleh mengubah urutan Petunjuk lain atau menghapus BOM."""
from random import Random

from app.engine.cards import candidates


def test_filtered_candidates_preserve_order_and_faces():
    rng = Random(7)
    hands = [[0, 1, 2, 3, 4, 5, 52, 53, 54], [52, 53, 106, 107, 160, 161]]
    hands.extend(rng.sample(range(162), size) for size in (1, 13, 32, 54, 81))
    for hand in hands:
        all_moves = list(candidates(hand))
        for sizes in ({1}, {2}, {3}, {5}, {4, 5}, {1, 4, 5}):
            assert list(candidates(hand, sizes)) == [
                move for move in all_moves if len(move) in sizes
            ]

"""Kartu fisik = 54 × indeks dek + wajah. Joker menempati indeks 52 dan 53."""

from collections import Counter, defaultdict

RANKS = "3456789TJQKA2"
SUITS = "♦♣♥♠"
NAMES = {
    1: "Single",
    2: "Pair",
    3: "Triple",
    10: "Straight",
    20: "Flush",
    30: "Full House",
    40: "Straight Flush",
    50: "Four of a Kind",
    60: "BOM empat simbol",
    70: "BOM royal",
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def classify(faces, bomb=False, royal_bomb=True):
    """Elemen pertama menentukan tipe, sisanya menjadi pemecah seri."""
    count = Counter(f // 4 for f in faces)
    rank, n = count.most_common(1)[0]
    suit = max(f % 4 for f in faces if f // 4 == rank)
    size = len(faces)
    if n == size and size <= 3:
        return [size, rank, suit]
    if bomb and n == size == 4 and len(set(faces)) == 4:
        return [60, rank]
    require(size == 5, "Kombinasi kartu tidak valid.")
    # Dalam beberapa dek, kartu pendamping boleh seangka dan simbol boleh berulang.
    if n >= 4:
        return [50, rank, suit]
    if sorted(count.values()) == [2, 3]:
        pair = next(r for r in count if r != rank)
        return [30, rank, pair, suit, max(f % 4 for f in faces if f // 4 == pair)]
    flush = len({f % 4 for f in faces}) == 1
    # Angka 2 hanya rendah pada straight.
    order = sorted(((-1 if f // 4 == 12 else f // 4), f % 4) for f in faces)
    high = order[-1][0]
    if len(count) == 5 and high - order[0][0] == 4:
        if flush:
            return [70 if bomb and royal_bomb and high == 11 else 40, suit, high]
        return [10, high, *(s for _, s in reversed(order))]
    if flush:
        return [20, suit, *sorted((f // 4 for f in faces), reverse=True)]
    raise ValueError("Lima kartu ini belum membentuk kombinasi.")


def validate(hand, moves, top, rules):
    ids = [m[0] for m in moves]
    require(
        1 <= len(ids) <= 5 and len(set(ids)) == len(ids) and set(ids) <= set(hand),
        "Periksa kepemilikan kartu.",
    )
    for card, face in moves:
        require(
            0 <= face < 52 and (card % 54 >= 52 or card % 54 == face),
            "Deklarasi kartu tidak valid.",
        )
    counter = bool(top and top["key"][0] >= 60)
    bomb = bool(rules["bomb"] and top and (counter or top["key"][:2] == [1, 12]))
    # Pertahankan aturan meja lama yang belum menyimpan opsi royal terpisah.
    royal_bomb = rules.get("royal_bomb", True)
    key = classify([f for _, f in moves], bomb, royal_bomb)
    if counter:
        require(key[0] >= 60 and key > top["key"], "Gunakan BOM yang lebih besar.")
    if rules["no_two"] and key[:2] == [1, 12] and len(hand) == 1:
        raise ValueError("Tidak boleh menutup dengan satu kartu 2.")
    if top and key[0] < 60:
        require(
            len(top["moves"]) == len(ids) and key >= top["key"],
            "Samakan jumlah kartu dan kalahkan kombinasi meja.",
        )
    return key


def candidates(hand, sizes=range(1, 6)):
    """Bangun pola dari kelompok rank/suit, hindari enumerasi C(81,5)."""
    ranks, suits = defaultdict(list), defaultdict(list)
    jokers = []
    for c in sorted(hand, key=lambda c: c % 54):
        f = c % 54
        if f >= 52:
            jokers.append(c)
        else:
            if 1 in sizes:
                yield [(c, f)]
            if len(sizes) > 1 or 1 not in sizes:
                ranks[f // 4].append((c, f))
            if 5 in sizes:
                suits[f % 4].append((c, f))
    if jokers and 1 in sizes:
        for f in range(52):
            yield [(jokers[0], f)]
    if len(sizes) == 1 and 1 in sizes:
        return
    # Triple dan empat kartu juga diperlukan untuk menyusun kombinasi lima kartu.
    groups = [n for n in (2, 3, 4) if n in sizes or (n >= 3 and 5 in sizes)]
    for r in range(13):
        group = ranks[r]
        for size in groups:
            natural = min(size, len(group))
            if natural + len(jokers) < size:
                continue
            for last in range(max(natural - 1, 0), max(1, len(group))):
                base = group[: natural - 1] + group[last : last + 1] if natural else []
                run = base + [(c, 4 * r + 3) for c in jokers[: size - natural]]
                if size < 4 and size in sizes:
                    yield run
                if size == 3 and 5 in sizes:
                    for other, pair in list(ranks.items()):
                        if other != r and len(pair) >= 2:
                            yield run + pair[:2]
                if size == 4 and 5 in sizes:
                    extra = next((p[0] for k, p in ranks.items() if k != r and p), None)
                    # Beri opsi lima seangka tanpa menggunakan kartu fisik dua kali.
                    if extra:
                        yield run + [extra]
                    if len(group) >= 5:
                        yield run + [next(p for p in group if p not in run)]
                    elif not extra and len(group) + len(jokers) >= 5:
                        yield run + [(jokers[4 - natural], 4 * r + 3)]
        if 4 not in sizes:
            continue
        unique = {f: c for c, f in group}
        missing = [f for f in range(r * 4, r * 4 + 4) if f not in unique]
        if len(missing) <= len(jokers):
            yield [(c, f) for f, c in unique.items()] + list(zip(jokers, missing))
    if 5 not in sizes:
        return
    for group in suits.values():
        if len(group) >= 5:
            yield group[:5]
            yield group[-5:]
    for start in range(-1, 8):
        for suit in (None, 0, 1, 2, 3):
            line = []
            for rank in range(start, start + 5):
                r = rank % 13
                found = [p for p in ranks[r] if suit is None or p[1] % 4 == suit]
                line.append(found[-1] if found else (None, r * 4 + (suit or 0)))
            if sum(c is None for c, _ in line) <= len(jokers):
                pool = iter(jokers)
                yield [(next(pool) if c is None else c, f) for c, f in line]

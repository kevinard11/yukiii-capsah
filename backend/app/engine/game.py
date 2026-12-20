"""Transisi pertandingan. Hanya view() yang dikirim ke browser."""

import random
import time

from .cards import NAMES, candidates, require, validate

rng = random.SystemRandom()


def create(rules, names, humans):
    deck = set(range(54 * rules["decks"]))
    excluded = set(rules["excluded"])
    require(excluded <= deck, "Kartu di luar dek.")
    cards = list(deck - excluded)
    n = len(names)
    require(
        len(cards) >= n and (rules["auto"] or len(cards) % n == 0),
        "Atur jumlah kartu agar terbagi rata.",
    )
    # Acak dahulu supaya kartu setara (termasuk dua warna joker) punya
    # peluang sama untuk dibuang. Urutan kartu yang dibagikan tetap acak.
    rng.shuffle(cards)
    discard = len(cards) % n
    discarded = sorted(cards, key=lambda c: min(c % 54, 52), reverse=True)[:discard]
    removed = set(discarded)
    cards = [c for c in cards if c not in removed]
    order = list(range(n))
    if rules["shuffle"]:
        rng.shuffle(order)
    elif rules.get("seats"):
        require(sorted(rules["seats"]) == order, "Kursi harus unik.")
        order = rules["seats"][:]
    if rules["left"]:
        order.reverse()
    hands = [sorted(cards[i::n], key=lambda c: c % 54) for i in range(n)]
    first = rules["first"]
    require(-1 <= first < n, "Pilih kursi pembuka.")
    if first == -1:
        threes = [(c % 54, i) for i, h in enumerate(hands) for c in h if c % 54 < 4]
        require(threes, "Tidak ada kartu 3. Pilih pembuka manual.")
        highest = max(threes)[0]
        first = next(i for i in order if (highest, i) in threes)
    g = {
        "names": names,
        "hands": hands,
        "discarded": discarded,
        "humans": humans,
        "rules": rules,
        "order": order,
        "turn": first,
        "top": None,
        "leaders": [],
        "skip": [],
        "round": 1,
        "history": [],
        "results": [""] * n,
        "finish": [],
        "charity": False,
        "duel": [],
        "done": False,
    }
    clock(g)
    return g


def clock(g):
    g["since"] = time.time()
    g["deadline"] = (
        time.time() + g["rules"]["seconds"] if g["rules"]["seconds"] else None
    )


def cycle(g, start):
    seats = g["order"]
    i = seats.index(start) + 1
    return [p for p in seats[i:] + seats[:i] if g["hands"][p]]


def reset(g, winner):
    g.update(
        top=None,
        leaders=[],
        skip=[],
        duel=[],
        round=g["round"] + 1,
        reactions=[],
        waris=[],
        turn=winner if g["hands"][winner] else cycle(g, winner)[0],
    )


def close_round(g, winner):
    # Tunggu semua balasan dan suit selesai. BOM memiliki aturan charity sendiri.
    if g["rules"].get("waris") and not g["hands"][winner]:
        g.update(turn=winner, waris=cycle(g, winner), duel=[])
    else:
        reset(g, winner)


def inherit(g, p, target, automatic=False):
    require(not g["done"] and g["turn"] == p, "Tunggu giliran Anda.")
    require(target in g.get("waris", []), "Pilih pemain aktif untuk membuka putaran.")
    label = "WARIS otomatis" if automatic else "WARIS"
    g["history"].append({
        "player": p,
        "round": g["round"],
        "moves": [],
        "label": f"{label} → {g['names'][target]}",
        "target": target,
    })
    reset(g, target)
    clock(g)


def advance(g, p, bomb=False):
    if g.get("reactions"):
        g["turn"] = g["reactions"][0]
        return
    active = cycle(g, p)
    if len(active) <= 1:
        if active and not g["results"][active[0]]:
            g["results"][active[0]] = "Pecundang"
        g["done"] = True
        return
    if bomb:
        reset(g, p)
        return
    for nxt in active:
        if nxt not in g["skip"] + g["leaders"]:
            g["turn"] = nxt
            return
    if len(g["leaders"]) > 1:
        g["duel"] = g["leaders"][:]
        g["turn"] = g["duel"][0]
    else:
        close_round(g, g["leaders"][0])


def play(g, p, moves, sign=None):
    require(not g["done"] and g["turn"] == p, "Tunggu giliran Anda.")
    require(not g.get("waris"), "Tentukan pembuka putaran berikutnya.")
    event = {"player": p, "round": g["round"], "moves": moves}
    hand = g["hands"][p]
    bomb = False
    if g.get("reactions") and not moves:
        g["reactions"].pop(0)
        event["label"] = "Lewati BOM"
        advance(g, g["top"]["player"])
    elif g["duel"]:
        require(sign in (0, 1, 2) and not moves, "Pilih batu, gunting atau kertas.")
        # Simpan pilihan pertama di server sampai peserta kedua memilih.
        if "secret_sign" not in g:
            g["secret_sign"] = sign
            g["turn"] = g["duel"][1]
            g["history"].append(
                {"player": p, "round": g["round"], "moves": [], "label": "Memilih suit"}
            )
            clock(g)
            return
        rival = g["duel"][0]
        other = g.pop("secret_sign")
        winner = p if (sign + 1) % 3 == other else rival
        event.update(label="Suit", signs=[sign, other], rival=rival)
        if sign != other:
            g["duel"].remove(rival if winner == p else p)
            event["winner"] = winner
        if len(g["duel"]) == 1:
            close_round(g, winner)
        else:
            g["turn"] = g["duel"][0]
    elif not moves:
        if not g["top"]:
            require(
                len(hand) == 1
                and hand[0] % 54 in range(48, 52)
                and g["rules"]["no_two"],
                "Pembuka harus bermain.",
            )
            hand.clear()
            g["results"][p] = "Gagal tutup dengan 2"
        else:
            g["skip"].append(p)
        event["label"] = "Lewat"
        advance(g, p)
    else:
        top = g["top"]
        key = validate(hand, moves, top, g["rules"])
        bomb = key[0] >= 60
        require(
            not g.get("reactions") or bomb, "Setelah lewat hanya BOM yang diizinkan."
        )
        event.update(label=NAMES[key[0]], key=key)
        for card, _ in moves:
            hand.remove(card)
        g["reactions"] = []
        if bomb:
            victim = top["player"]
            g["results"][victim] = "Pecundang · BOM"
            g["results"][p] = "Pemenang BOM"
            # Pelaku dan korban keluar. Kartu tersisa tidak masuk ringkasan kartu keluar.
            g["hands"][victim] = []
            hand.clear()
            if victim in g["finish"]:
                g["finish"].remove(victim)
            g["finish"].insert(0, p)
            g["charity"] = True
            event["victim"] = victim
        else:
            if not hand:
                g["finish"].append(p)
                g["results"][p] = "Selesai"
            if key[:2] == [1, 12] and g["rules"]["bomb"]:
                # Tawarkan reaksi sebelum putaran ditutup, juga setelah skip.
                g["reactions"] = [
                    seat
                    for seat in cycle(g, p)
                    if seat != p
                    and seat in g["skip"]
                    and hint(g["hands"][seat], event, g["rules"], bomb_only=True)
                ]
        g["leaders"] = g["leaders"] + [p] if top and key == top["key"] else [p]
        g["top"] = event
        if not g["done"]:
            advance(g, p, bomb)
    g["history"].append(event)
    clock(g)


def hint(hand, top, rules, offset=0, bomb_only=False):
    def score(move):
        key = validate(hand, move, top, rules)
        left = set(hand) - {c for c, _ in move}
        stranded = (
            rules["no_two"]
            and len(left) == 1
            and next(iter(left)) % 54 in range(48, 52)
        )
        if rules["level"] in ("hard", "expert"):
            # Hindari memecah pasangan dan menghabiskan joker terlalu dini.
            groups = [c % 54 // 4 for c in left]
            singles = sum(groups.count(r) == 1 for r in set(groups))
            cost = singles + sum(c % 54 >= 52 for c, _ in move) * 2
            if rules["level"] == "expert":
                # Perkirakan risiko single dari sampel kartu tak terlihat.
                unseen = [c for c in range(54 * rules["decks"]) if c not in hand]
                if unseen and key[0] == 1:
                    sample = rng.sample(unseen, min(24, len(unseen)))
                    cost += sum(c % 54 > move[0][1] for c in sample) / len(sample)
            return (stranded, bool(left), key[0] < 60, cost - len(move), key)
        return (stranded, -len(move) if rules["level"] != "easy" else len(move), key)

    options = {}
    for move in candidates(hand):
        try:
            value = score(move)
        except ValueError:
            continue
        if bomb_only and len(move) < 4:
            continue
        options[tuple(sorted(move))] = (value, move)
    if not options:
        return []
    ordered = sorted(options.values(), key=lambda item: item[0])
    return ordered[offset % len(ordered)][1]


def auto_turn(g):
    if g["done"]:
        return False
    p = g["turn"]
    if p < g["humans"] and (not g["deadline"] or time.time() < g["deadline"]):
        return False
    if time.time() - g["since"] < 0.65:
        return False
    if g.get("waris"):
        inherit(g, p, g["waris"][0], automatic=True)
    elif g["duel"]:
        play(g, p, [], rng.randrange(3))
    else:
        play(
            g,
            p,
            hint(
                g["hands"][p], g["top"], g["rules"], bomb_only=bool(g.get("reactions"))
            ),
        )
    return True


def view(g, p, reveal=False):
    return {
        **{
            k: v
            for k, v in g.items()
            if k
            not in ("hands", "since", "rules", "secret_sign", "reactions", "history")
        },
        "excluded": g["rules"].get("excluded", []),
        "hand": g["hands"][p]
        if not g.get("local") or (reveal and not g["done"])
        else [],
        "bombOnly": bool(g.get("reactions")),
        "me": p,
        "counts": list(map(len, g["hands"])),
        "version": len(g["history"]),
        "history": g["history"],
    }

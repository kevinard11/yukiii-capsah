"""Transisi pertandingan. Hanya view() yang dikirim ke browser."""

import random
import time

from . import voting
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
    if rules.get("random_discard"):
        # Ambil sisa dari dek acak. Ulangi hanya bila pembuka otomatis kehilangan semua 3.
        if rules["first"] == -1:
            require(
                any(c % 54 < 4 for c in cards),
                "Tidak ada kartu 3. Pilih pembuka manual.",
            )
            while not any(c % 54 < 4 for c in cards[discard:]):
                rng.shuffle(cards)
        discarded = cards[:discard]
    else:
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
    if (
        g["rules"].get("waris")
        and not g["hands"][winner]
        and winner not in g.get("kicked", [])
    ):
        g.update(turn=winner, waris=cycle(g, winner), duel=[])
    else:
        reset(g, winner)


def inherit(g, p, target, automatic=False):
    require(not g["done"] and g["turn"] == p, "Tunggu giliran Anda.")
    require(target in g.get("waris", []), "Pilih pemain aktif untuk membuka putaran.")
    label = "WARIS otomatis" if automatic else "WARIS"
    g["history"].append(
        {
            "player": p,
            "round": g["round"],
            "moves": [],
            "label": f"{label} → {g['names'][target]}",
            "target": target,
        }
    )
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
        close_round(g, p)
        return
    # Seri masih sementara selama ada penantang yang belum lewat.
    for nxt in active:
        if nxt not in g["skip"] + g["leaders"]:
            g["turn"] = nxt
            return
    if len(g["leaders"]) > 1:
        # Setelah penantang habis, pemimpin yang seri boleh menaikkan
        # nilai sesuai arah meja. Lewat tetap memberi hak ikut suit.
        for nxt in active:
            if nxt in g["leaders"] and nxt not in g["skip"]:
                g["turn"] = nxt
                return
        g["duel"] = g["leaders"][:]
        g["turn"] = g["duel"][0]
    else:
        close_round(g, g["leaders"][0])


def vote_kick(g, p, agree):
    if not voting.cast(g, p, agree):
        return
    # Pertahankan kartu meja. Jika pemimpin dikeluarkan, ia tidak bisa ikut suit.
    removed = g["kicked"][-1]
    if removed in g["leaders"] and len(g["leaders"]) > 1:
        g["leaders"].remove(removed)
    if removed == g["turn"]:
        advance(g, removed)
        clock(g)


def resolve_bomb(g):
    # Baru tetapkan peringkat saat tidak ada lagi balasan BOM.
    winner = g["top"]["player"]
    g["finish"].append(winner)
    g["results"][winner] = "Pemenang BOM"
    g["charity"] = True
    advance(g, winner, True)


def offer_voters(g, owner):
    # Pemain yang sudah lewat hanya boleh bereaksi terhadap BOM, bukan penawaran.
    return [s for s in cycle(g, owner) if s != owner and s not in g["skip"]]


def start_offer(g, p):
    # Reaksi BOM tetap diproses lebih dahulu, tanpa membuka kartu pemilik BOM.
    if g["done"] or g.get("reactions") or not g["top"] or g["leaders"] != [p]:
        return
    voters = offer_voters(g, p)
    if voters:
        g["offer"] = {"owner": p, "pending": voters, "accepted": [], "card": None}
        g["turn"] = p


def can_vote_offer(g, p):
    offer = g.get("offer")
    return bool(
        offer
        and offer["card"]
        and not g["done"]
        and p in offer["pending"]
        and p not in offer["accepted"]
        and p in offer_voters(g, offer["owner"])
    )


def finish_offer(g, offer, event):
    owner = offer["owner"]
    event["label"] += f" · {g['names'][owner]} menang putaran"
    event["skipped"] = offer["accepted"]
    del g["offer"]
    reset(g, owner)
    g["history"].append(event)
    if g["rules"].get("offer_mode", "auto") == "auto":
        play(g, owner, [offer["card"]])
    else:
        clock(g)


def repair_offer(g):
    # Meja versi sebelumnya bisa masih menunggu suara dari kursi yang sudah lewat.
    offer = g.get("offer")
    if not offer or g["done"]:
        return False
    owner = offer["owner"]
    voters = offer_voters(g, owner)
    accepted = [s for s in offer["accepted"] if s in voters]
    pending = [s for s in voters if s not in accepted]
    if pending == offer["pending"] and accepted == offer["accepted"]:
        return False
    offer.update(accepted=accepted, pending=pending)
    event = {
        "player": owner,
        "round": g["round"],
        "moves": [],
        "label": "Pemilih penawaran diperbarui",
    }
    if not pending and accepted and offer["card"]:
        finish_offer(g, offer, event)
        return True
    if not pending:
        del g["offer"]
        advance(g, owner)
    else:
        g["turn"] = pending[0] if offer["card"] else owner
    g["history"].append(event)
    clock(g)
    return True


def offer_action(g, p, action, moves=(), automatic=False):
    offer = g.get("offer")
    require(offer and not g["done"], "Penawaran sudah berakhir.")
    owner = offer["owner"]
    event = {"player": p, "round": g["round"], "moves": []}
    auto_open = g["rules"].get("offer_mode", "auto") == "auto"
    if offer["card"] is None:
        require(
            p == owner == g["turn"] and action in ("offer", "cancel_offer"),
            "Pilih kartu atau batalkan.",
        )
        if action == "offer":
            require(len(moves) == 1, "Tawarkan tepat satu kartu.")
            card, face = moves[0]
            if auto_open:
                # Pembuka harus sah, termasuk aturan larangan menutup dengan 2.
                validate(g["hands"][p], moves, None, g["rules"])
            else:
                require(card in g["hands"][p], "Kartu bukan milik Anda.")
                face = card % 54
            offer["card"] = [card, face]
            offer["openedAtVersion"] = len(g["history"]) + 1
            g["turn"] = offer["pending"][0]
            event.update(label="Menawarkan kartu", offered=offer["card"])
        else:
            event["label"] = "Penawaran dibatalkan"
            del g["offer"]
            advance(g, owner)
    else:
        require(
            action in ("accept", "reject") and can_vote_offer(g, p),
            "Tentukan pilihan setuju atau tolak.",
        )
        if action == "reject":
            event["label"] = "Menolak tawaran"
            del g["offer"]
            # Persetujuan sebelumnya bukan skip jika tidak bulat.
            advance(g, owner)
        else:
            event["label"] = "Menyetujui tawaran"
            offer["accepted"].append(p)
            offer["pending"].remove(p)
            if not offer["pending"]:
                if automatic:
                    event["label"] += " (otomatis)"
                finish_offer(g, offer, event)
                return
            g["turn"] = offer["pending"][0]
    if automatic:
        event["label"] += " (otomatis)"
    g["history"].append(event)
    # Pemilih daring berbagi satu batas waktu meski suara masuk bersamaan.
    if action != "accept" or g.get("local"):
        clock(g)


def auto_offer(g, p):
    card = g["offer"]["card"]
    if card is None:
        action = "cancel_offer"
    else:
        # Waktu pemain habis bukan persetujuan. Bot hanya melihat tawaran
        # dan kartunya sendiri, serta menerima kartu kecil yang bisa dibalas.
        accepts = (
            p >= g["humans"]
            and card[1] < 20
            and any(c % 54 >= card[1] for c in g["hands"][p])
        )
        action = "accept" if accepts else "reject"
    offer_action(g, p, action, automatic=True)


def play(g, p, moves, sign=None, propose=False):
    require(not g["done"] and g["turn"] == p, "Tunggu giliran Anda.")
    require(not g.get("offer"), "Selesaikan penawaran terlebih dahulu.")
    require(sign is None or g["duel"], "Tunggu semua penantang selesai sebelum suit.")
    require(not g.get("waris"), "Tentukan pembuka putaran berikutnya.")
    event = {"player": p, "round": g["round"], "moves": moves}
    hand = g["hands"][p]
    if propose:
        require(
            moves
            and not g["duel"]
            and not g.get("reactions")
            and len(hand) > len(moves),
            "Mainkan kartu biasa dan sisakan kartu untuk ditawarkan.",
        )
    if g.get("reactions") and not moves:
        g["reactions"].pop(0)
        event["label"] = "Lewati BOM"
        if not g["reactions"] and g["top"]["key"][0] >= 60:
            resolve_bomb(g)
        else:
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
        if p in g["leaders"]:
            require(key != top["key"], "Naikkan nilai kartu atau pilih Lewat.")
        bomb = key[0] >= 60
        if propose:
            require(
                not bomb and (not top or key != top["key"]),
                "Tidak bisa menawar pada BOM atau kartu seri. Gunakan Mainkan.",
            )
        require(
            not g.get("reactions") or bomb, "Setelah lewat hanya BOM yang diizinkan."
        )

        # Urutkan wajah yang dimainkan, termasuk nilai yang dipilih untuk Joker.
        def sequence(move):
            face = move[1]
            return face - 52 if key[0] in (10, 40) and face >= 48 else face

        event.update(label=NAMES[key[0]], key=key, moves=sorted(moves, key=sequence))
        for card, _ in moves:
            hand.remove(card)
        g["reactions"] = []
        if bomb:
            victim = top["player"]
            if g.get("bombVictims"):
                g["results"][g["bombVictims"][-1]] = "Korban BOM"
            g["results"][victim] = "Pecundang · BOM"
            g.setdefault("bombVictims", []).append(victim)
            g["results"][p] = "BOM sementara"
            # Pelaku dan korban keluar. Kartu tersisa tidak masuk ringkasan kartu keluar.
            g["hands"][victim] = []
            hand.clear()
            if victim in g["finish"]:
                g["finish"].remove(victim)
            event["victim"] = victim
            g["reactions"] = [
                i
                for i in cycle(g, p)
                if hint(g["hands"][i], event, g["rules"], bomb_only=True)
            ]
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
        # Tandai semua lawan sebelum menentukan giliran dan peserta penawaran.
        # Pemimpin yang seri tetap berhak ikut suit.
        if not bomb and len(moves) > 1:
            short = [
                seat
                for seat in cycle(g, p)
                if seat not in g["leaders"]
                and seat not in g["skip"]
                and len(g["hands"][seat]) < len(moves)
            ]
            if short:
                g["skip"].extend(short)
                event["autoSkipped"] = short
        if not g["done"]:
            if bomb and not g["reactions"]:
                resolve_bomb(g)
            else:
                advance(g, p)
            if propose:
                start_offer(g, p)
    g["history"].append(event)
    clock(g)


def hint(hand, top, rules, offset=0, bomb_only=False, raise_only=False):
    def score(move):
        key = validate(hand, move, top, rules)
        if raise_only:
            require(key != top["key"], "Nilai harus lebih tinggi.")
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


def prepare(g):
    g.update(preparing=time.time() + 60, ready=[], deadline=None)


def start_round_clock(g):
    g.pop("preparing")
    g.pop("ready")
    clock(g)


def ready(g, member):
    require(g.get("preparing"), "Permainan sudah dimulai.")
    if member not in g["ready"]:
        g["ready"].append(member)
    if len(g["ready"]) == (1 if g.get("local") else g["humans"]):
        start_round_clock(g)


def can_skip(g, p):
    return bool(
        g["top"]
        and not g["done"]
        and not g["duel"]
        and not g.get("reactions")
        and not g.get("offer")
        and not g.get("waris")
        and p != g["turn"]
        and p not in g["leaders"] + g["skip"]
        and g["hands"][p]
    )


def skip_early(g, p):
    require(can_skip(g, p), "Belum bisa lewat atau sudah lewat.")
    # Giliran dan batas waktu pemain yang sedang berpikir tetap sama.
    g["skip"].append(p)
    g["history"].append(
        {
            "player": p,
            "round": g["round"],
            "moves": [],
            "label": "Lewat lebih awal",
            "early": True,
        }
    )


def timeout_skip(g, p):
    hand = g["hands"][p]
    blocked_two = len(hand) == 1 and hand[0] % 54 in range(48, 52) and g["rules"]["no_two"]
    if g["top"] or blocked_two:
        # Pakai aturan lewat biasa, termasuk reaksi BOM dan gagal tutup dengan 2.
        play(g, p, [])
        return

    # Meja kosong belum memiliki pemimpin. Alihkan hak membuka saja,
    # agar pemain tetap bisa membalas setelah kartu pertama keluar.
    g["history"].append(
        {"player": p, "round": g["round"], "moves": [], "label": "Waktu habis · Lewat"}
    )
    g["turn"] = cycle(g, p)[0]
    clock(g)


def auto_turn(g):
    if g["done"]:
        return False
    if g.get("ballot"):
        if time.time() >= g["ballot"]["until"]:
            voting.resolve(g, False)
            return True
        return False
    if g.get("preparing"):
        if time.time() < g["preparing"]:
            return False
        start_round_clock(g)
        return True
    p = g["turn"]
    if p < g["humans"] and (not g["deadline"] or time.time() < g["deadline"]):
        return False
    if time.time() - g["since"] < 0.65:
        return False
    if g.get("offer"):
        auto_offer(g, p)
    elif g.get("waris"):
        inherit(g, p, g["waris"][0], automatic=True)
    elif g["duel"]:
        play(g, p, [], rng.randrange(3))
    # Ruang sebelum opsi ini ditambahkan tetap menggunakan aksi otomatis.
    elif p < g["humans"] and g["rules"].get("timeout_action", "auto") == "skip":
        timeout_skip(g, p)
    else:
        play(
            g,
            p,
            hint(
                g["hands"][p], g["top"], g["rules"],
                bomb_only=bool(g.get("reactions")),
                raise_only=p in g["leaders"],
            ),
        )
    return True


def view(g, p, reveal=False):
    hand = g["hands"][p] if not g.get("local") or (reveal and not g["done"]) else []
    groups = g.get("groups", {}).get(str(p), {})
    # Pada perangkat bersama, tunggu pemilik tangan membuka kartunya.
    acting = p == g["turn"] and bool(hand) and not g["done"]
    reacting = bool(g.get("reactions"))
    bomb_hint = []
    if (
        acting
        and not reacting
        and g["rules"]["bomb"]
        and g["top"]
        and g["top"]["key"][:2] == [1, 12]
        and not (g["duel"] or g.get("offer") or g.get("waris") or g.get("ballot"))
    ):
        bomb_hint = hint(hand, g["top"], g["rules"], bomb_only=True)
    # Pertahankan versi transaksi sekalipun langkah privat tidak tampil di riwayat.
    history = [e for e in g["history"] if e["label"] != "Lewati BOM"]
    return {
        **{
            k: v
            for k, v in g.items()
            if k
            not in (
                "hands",
                "groups",
                "since",
                "rules",
                "secret_sign",
                "proposals",
                "ballot",
                "reactions",
                "history",
            )
        },
        **voting.public(g, p),
        "excluded": g["rules"].get("excluded", []),
        "hand": hand,
        "groups": {str(c): groups[str(c)] for c in hand if str(c) in groups},
        "skippable": [i for i in range(len(g["names"])) if can_skip(g, i)],
        "canVoteOffer": can_vote_offer(g, p),
        "offerMode": g["rules"].get("offer_mode", "auto"),
        "turn": -1 if reacting and not g.get("local") and p != g["turn"] else g["turn"],
        "raiseOnly": acting and p in g["leaders"] and len(g["leaders"]) > 1 and not g["duel"],
        "bombOnly": reacting and acting,
        "bombHint": bomb_hint,
        "me": p,
        "counts": list(map(len, g["hands"])),
        "version": len(g["history"]),
        "history": history,
    }

"""Pemungutan suara rahasia untuk meja dengan sesi pemain terpisah."""

import time

from .cards import require


def availability(g, p):
    """Gunakan syarat yang sama untuk penjelasan di menu dan validasi usulan."""
    if g["done"]:
        return [], "Permainan sudah selesai."
    if g.get("local"):
        return (
            [],
            "Anda bermain bergantian di satu perangkat. Voting rahasia memerlukan akun terpisah. Masuk melalui KevInside dan buat ruang dengan minimal tiga pemain.",
        )
    if g["humans"] != len(g["names"]):
        return (
            [],
            "Anda bermain dengan bot. Untuk voting, masuk melalui KevInside, pilih Buat ruang dan ajak minimal dua pemain lain.",
        )
    if g.get("ballot"):
        return (
            [],
            "Voting sedang berlangsung. Lihat hasil atau berikan suara di bawah meja.",
        )
    if not g["hands"][p]:
        return [], "Hanya pemain yang masih memegang kartu yang dapat mengusulkan kick."
    active = [i for i, hand in enumerate(g["hands"]) if hand]
    if len(active) < 3:
        return [], "Voting membutuhkan minimal tiga pemain aktif."
    if g.get("preparing"):
        return (
            [],
            "Meja masih dalam persiapan. Voting tersedia setelah semua pemain siap atau waktu persiapan habis.",
        )
    if g.get("waris") or g.get("offer") or g.get("reactions") or g["duel"]:
        return (
            [],
            "Tunggu penawaran, WARIS, reaksi BOM atau suit selesai untuk memulai voting.",
        )
    used = g.get("proposals", {}).get(str(p), [])
    eligible = [i for i in active if i != p and i not in used]
    if not eligible:
        return (
            [],
            "Anda sudah mengusulkan semua lawan yang masih aktif. Setiap lawan hanya bisa diusulkan sekali per pertandingan.",
        )
    return eligible, ""


def targets(g, p):
    return availability(g, p)[0]


def public(g, p):
    eligible, reason = availability(g, p)
    vote = g.get("ballot")
    result = {"kickTargets": eligible, "kickReason": reason}
    if not vote:
        return result
    return {
        **result,
        "vote": {
            "target": vote["target"],
            "until": vote["until"],
            "eligible": p in vote["pending"],
        },
    }


def propose(g, p, target):
    require(target in targets(g, p), "Pemain tidak dapat diusulkan lagi saat ini.")
    g.setdefault("proposals", {}).setdefault(str(p), []).append(target)
    now = time.time()
    g["ballot"] = {
        "target": target,
        "until": now + 45,
        "pending": [i for i, h in enumerate(g["hands"]) if h and i not in (p, target)],
        "remaining": max(0, g["deadline"] - now) if g["deadline"] else None,
    }
    g["deadline"] = None


def resolve(g, approved):
    vote = g.pop("ballot")
    target = vote["target"]
    if vote["remaining"] is not None:
        g["deadline"] = time.time() + vote["remaining"]
    g["history"].append(
        {
            "player": target,
            "round": g["round"],
            "moves": [],
            "label": "Dikeluarkan lewat voting" if approved else "Voting dibatalkan",
        }
    )
    if not approved:
        return
    g.setdefault("kicked", []).append(target)
    g["hands"][target] = []
    g["results"][target] = "Pecundang · Dikeluarkan"
    if target == g.get("host", 0):
        g["host"] = next(i for i, h in enumerate(g["hands"]) if h)


def cast(g, p, agree):
    vote = g.get("ballot")
    require(vote and p in vote["pending"] and agree is not None, "Suara tidak berlaku.")
    vote["pending"].remove(p)
    if not agree or not vote["pending"]:
        resolve(g, agree)
        return agree
    return False

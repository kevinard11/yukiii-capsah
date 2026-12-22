"""Grup menggunakan ID sesi KevInside. Klien hanya melihat nama dan kode permintaan."""

import secrets

from sqlalchemy import text

from .engine.cards import require

ACTIONS = {"club_create", "club_request", "club_approve", "club_reject", "club_delete"}


def membership(conn, club, uid):
    row = conn.execute(
        text("""SELECT c.title FROM clubs c JOIN club_members m ON m.club=c.code
        WHERE c.code=:club AND m.account=:uid AND m.approved FOR SHARE OF c"""),
        {"club": club, "uid": uid},
    ).scalar()
    require(row, "Ruang khusus anggota grup.")
    return row


def opener(conn, club, key):
    # Tiket anggota yang sudah disetujui menjadi penanda lokal grup, tanpa membuka ID akun.
    member = conn.execute(
        text("""SELECT account, nickname FROM club_members
        WHERE club=:club AND approved AND ticket=:key"""),
        {"club": club, "key": key},
    ).first()
    require(member, "Pilih pembuka dari anggota grup yang sudah disetujui.")
    return member


def reserved(first, members, capacity, uid):
    return bool(
        first
        and first not in members
        and uid != first
        and uid not in members
        and len(members) == capacity - 1
    )


def clubs_for(conn, uid):
    rows = conn.execute(
        text("""SELECT c.code,c.title,c.owner_id=:uid AS owner, mine.approved AS joined,
        m.nickname,m.score,m.approved,m.ticket
        FROM clubs c JOIN club_members mine ON c.code=mine.club AND mine.account=:uid
        LEFT JOIN club_members m ON c.code=m.club AND mine.approved AND (m.approved OR c.owner_id=:uid)
        ORDER BY c.title,m.score DESC,m.nickname"""),
        {"uid": uid},
    )
    clubs = {}
    for r in rows:
        club = clubs.setdefault(
            r.code,
            {
                "code": r.code,
                "title": r.title,
                "owner": r.owner,
                "joined": r.joined,
                "members": [],
                "requests": [],
                "rooms": [],
            },
        )
        if r.approved:
            club["members"].append(
                {"name": r.nickname, "score": r.score, "memberKey": r.ticket}
            )
        elif r.ticket:
            club["requests"].append({"name": r.nickname, "ticket": r.ticket})
    approved = [code for code, c in clubs.items() if c["joined"]]
    if approved:
        # Hanya metadata lobi yang belum penuh. Keanggotaan diperiksa lagi saat bergabung.
        rooms = conn.execute(
            text("""
            SELECT state->>'club' AS club, code, state->'names'->>0 AS host,
                   jsonb_array_length(members) AS occupied,
                   (state->'rules'->>'players')::int AS capacity,
                   members, state->>'openingAccount' AS opener,
                   state->>'openingName' AS "openingName"
            FROM rooms
            WHERE state->>'club' = ANY(:approved) AND state->>'lobby'='true'
              AND jsonb_array_length(members) < (state->'rules'->>'players')::int
            ORDER BY updated_at DESC
        """),
            {"approved": approved},
        )
        for room in rooms.mappings():
            info = dict(room)
            members = info.pop("members")
            info["seated"] = uid in members
            info["reserved"] = reserved(
                info.pop("opener"), members, info["capacity"], uid
            )
            clubs[room["club"]]["rooms"].append(info)
    return list(clubs.values())


def manage(conn, user, a):
    uid, name = user
    require(
        not uid.startswith("guest-"), "Masuk melalui KevInside untuk mengelola grup."
    )
    club = a.club.strip().upper()
    create = a.action == "club_create"
    if create:
        club = secrets.token_hex(6).upper()
        require(a.title.strip(), "Isi nama grup.")
        conn.execute(
            text("INSERT INTO clubs(code,title,owner_id) VALUES(:club,:title,:uid)"),
            {"club": club, "title": a.title.strip(), "uid": uid},
        )
    owner = conn.execute(
        text("SELECT owner_id FROM clubs WHERE code=:club FOR UPDATE"), {"club": club}
    ).scalar()
    require(owner, "Grup tidak ditemukan.")
    if create or a.action == "club_request":
        conn.execute(
            text("""INSERT INTO club_members(club,account,nickname,ticket,approved)
            VALUES(:club,:uid,:name,:ticket,:approved) ON CONFLICT DO NOTHING"""),
            {
                "club": club,
                "uid": uid,
                "name": name,
                "ticket": secrets.token_hex(12),
                "approved": create,
            },
        )
        return
    require(owner == uid, "Hanya pemilik grup.")
    if a.action == "club_delete":
        active = conn.execute(
            text("""SELECT 1 FROM rooms WHERE state->>'club'=:club
            AND state->>'done' IS DISTINCT FROM 'true' LIMIT 1"""),
            {"club": club},
        ).first()
        require(not active, "Hentikan atau selesaikan semua ruang grup dahulu.")
        conn.execute(text("DELETE FROM clubs WHERE code=:club"), {"club": club})
        return
    query = (
        text(
            "UPDATE club_members SET approved=true WHERE club=:club AND ticket=:ticket AND NOT approved"
        )
        if a.action == "club_approve"
        else text(
            "DELETE FROM club_members WHERE club=:club AND ticket=:ticket AND NOT approved"
        )
    )
    require(
        conn.execute(query, {"club": club, "ticket": a.ticket}).rowcount,
        "Permintaan sudah diproses.",
    )


def points_for(state, seat):
    victims = state.get("bombVictims", [])
    if seat in victims:
        return -1 if victims[-1] == seat else 0
    if seat in state.get("kicked", []) or state["results"][seat].startswith("Gagal"):
        return -1
    if seat in state["finish"]:
        return {0: 4, 1: 2}.get(state["finish"].index(seat), 0)
    return -1 if not victims and state["results"][seat] == "Pecundang" else 0


def award(conn, state, members):
    # Pemanggil sudah mengunci baris rooms. Skor dan penanda disimpan dalam satu transaksi.
    if (
        not state.get("club")
        or not state.get("done")
        or state.get("stopped")
        or state.get("scored")
    ):
        return
    for seat, uid in enumerate(members):
        points = points_for(state, seat)
        conn.execute(
            text(
                "UPDATE club_members SET score=score+:points WHERE club=:club AND account=:uid AND approved"
            ),
            {"points": points, "club": state["club"], "uid": uid},
        )
    state["scored"] = True

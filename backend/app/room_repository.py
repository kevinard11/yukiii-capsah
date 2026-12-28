"""Penyimpanan ruang dan grup memakai koneksi transaksi yang sama."""

from contextlib import contextmanager

from sqlalchemy import bindparam, text
from sqlalchemy.dialects.postgresql import JSONB

from . import clubs
from .engine.cards import require


@contextmanager
def room_transaction(engine):
    with engine.begin() as conn:
        yield PostgresRooms(conn)


class PostgresRooms:
    def __init__(self, conn):
        self.conn = conn

    def clubs_for(self, uid):
        return clubs.clubs_for(self.conn, uid)

    def manage(self, user, action):
        clubs.manage(self.conn, user, action)

    def membership(self, club, uid):
        return clubs.membership(self.conn, club, uid)

    def opener(self, club, member):
        return clubs.opener(self.conn, club, member)

    def award(self, state, members):
        clubs.award(self.conn, state, members)

    def save(self, code, members, state):
        stmt = text("""INSERT INTO rooms(code,members,state) VALUES(:c,:m,:s)
          ON CONFLICT(code) DO UPDATE SET members=:m,state=:s,updated_at=now()""").bindparams(
            bindparam("m", type_=JSONB), bindparam("s", type_=JSONB)
        )
        self.conn.execute(stmt, {"c": code, "m": members, "s": state})

    def leaderboard(self):
        # Hanya hasil multiplayer. Jangan ikutkan ID akun dalam respons publik.
        rows = self.conn.execute(
            text("""
            WITH results AS (
                SELECT member, state->'names'->>(seat::int-1) AS name, updated_at,
                       CASE WHEN (state->'results') ? 'Bomb Winner'
                         THEN state->'results'->>(seat::int-1)='Bomb Winner'
                         ELSE state->'finish'->>0=(seat-1)::text END AS won
                FROM rooms CROSS JOIN LATERAL jsonb_array_elements_text(members)
                  WITH ORDINALITY AS seats(member,seat)
                WHERE jsonb_array_length(members)>1 AND NOT (state ? 'club') AND state->>'done'='true' AND state->>'stopped' IS DISTINCT FROM 'true'
            )
            SELECT (array_agg(name ORDER BY updated_at DESC))[1], count(*), count(*) FILTER (WHERE won)
            FROM results GROUP BY member ORDER BY 3 DESC,2 DESC LIMIT 10
        """)
        )
        return [
            {"name": name, "games": games, "wins": wins} for name, games, wins in rows
        ]

    def unchanged(self, code, stamp, uid):
        # xmin berubah juga untuk chat dan susunan kartu yang tidak menambah riwayat.
        return self.conn.scalar(
            text("""SELECT xmin::text = :stamp AND members ? :uid
                    FROM rooms WHERE code=:code"""),
            {"code": code, "stamp": stamp, "uid": uid},
        )

    def lock_room(self, code):
        row = self.conn.execute(
            text("SELECT members,state,xmin::text FROM rooms WHERE code=:c FOR UPDATE"),
            {"c": code},
        ).first()
        require(row, "Meja tidak ditemukan.")
        return row

    def recent(self, uid):
        rows = self.conn.execute(
            text("""SELECT code,state->>'done',state->'results',members,state->'names',state->>'clubTitle'
            FROM rooms WHERE members @> jsonb_build_array(CAST(:uid AS text))
            ORDER BY updated_at DESC LIMIT 30"""),
            {"uid": uid},
        )
        return [
            {
                "code": c,
                "done": d == "true",
                "result": r[m.index(uid)] if r else "",
                "names": n,
                "clubTitle": club_title,
            }
            for c, d, r, m, n, club_title in rows
        ]

    def purge_guests(self):
        self.conn.execute(
            text("""DELETE FROM rooms WHERE members->>0 LIKE 'guest-%'
            AND updated_at < now() - interval '24 hours'""")
        )

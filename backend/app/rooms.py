"""Penyimpanan pertandingan dan validasi akses pada transaksi PostgreSQL."""

import os
import secrets

from sqlalchemy import bindparam, create_engine, text
from sqlalchemy.dialects.postgresql import JSONB

from .engine.cards import require
from .engine.game import auto_turn, create, hint, inherit, play, view

db = create_engine(
    os.environ["DATABASE_URL"], pool_size=4, max_overflow=2, pool_pre_ping=True
)
bots = ["Nara", "Bima", "Sora", "Luna", "Rio", "Ayu", "Jati", "Awan", "Mika"]


def save(conn, code, members, state):
    stmt = text("""INSERT INTO rooms(code,members,state) VALUES(:c,:m,:s)
      ON CONFLICT(code) DO UPDATE SET members=:m,state=:s,updated_at=now()""").bindparams(
        bindparam("m", type_=JSONB), bindparam("s", type_=JSONB)
    )
    conn.execute(stmt, {"c": code, "m": members, "s": state})


def leaderboard(conn):
    # Hanya hasil multiplayer. Jangan ikutkan ID akun dalam respons publik.
    rows = conn.execute(
        text("""
        WITH results AS (
            SELECT member, state->'names'->>(seat::int-1) AS name, updated_at,
                   CASE WHEN (state->'results') ? 'Bomb Winner'
                     THEN state->'results'->>(seat::int-1)='Bomb Winner'
                     ELSE state->'finish'->>0=(seat-1)::text END AS won
            FROM rooms CROSS JOIN LATERAL jsonb_array_elements_text(members)
              WITH ORDINALITY AS seats(member,seat)
            WHERE jsonb_array_length(members)>1 AND state->>'done'='true' AND state->>'stopped' IS DISTINCT FROM 'true'
        )
        SELECT (array_agg(name ORDER BY updated_at DESC))[1], count(*), count(*) FILTER (WHERE won)
        FROM results GROUP BY member ORDER BY 3 DESC,2 DESC LIMIT 10
    """)
    )
    return [{"name": name, "games": games, "wins": wins} for name, games, wins in rows]


def process(user, a):
    uid, name = user
    guest = uid.startswith("guest-")
    with db.begin() as conn:
        if a.action == "list":
            rows = conn.execute(
                text("""SELECT code,state->>'done',state->'results',members,state->'names'
                FROM rooms WHERE members @> jsonb_build_array(CAST(:uid AS text))
                ORDER BY updated_at DESC LIMIT 30"""),
                {"uid": uid},
            )
            games = [
                {
                    "code": c,
                    "done": d == "true",
                    "result": r[m.index(uid)] if r else "",
                    "names": n,
                }
                for c, d, r, m, n in rows
            ]
            return {
                "name": name,
                "guest": guest,
                "games": games,
                "ranking": [] if guest else leaderboard(conn),
            }
        code = a.code
        dirty = False
        if a.action in ("new", "room", "local"):
            lobby = a.action == "room"
            require(not lobby or not guest, "Login KevInside untuk bermain bersama.")
            if guest:
                conn.execute(
                    text("""DELETE FROM rooms WHERE members->>0 LIKE 'guest-%'
                    AND updated_at < now() - interval '24 hours'""")
                )
            code = secrets.token_hex(5).upper()
            rules = a.rules.model_dump()
            members = [uid]
            names = [name] + bots[: rules["players"] - 1]
            if a.action == "local":
                names = [n.strip() for n in a.names]
                require(
                    len(names) == rules["players"]
                    and all(1 <= len(n) <= 20 for n in names)
                    and len({n.casefold() for n in names}) == len(names),
                    "Isi nama berbeda untuk setiap pemain.",
                )
                state = create(rules, names, len(names))
                state["local"] = True
            else:
                state = create(rules, names, 1)
            if lobby:
                state = {"lobby": True, "names": [name], "rules": rules}
            dirty = True
        else:
            row = conn.execute(
                text("SELECT members,state FROM rooms WHERE code=:c FOR UPDATE"),
                {"c": code},
            ).first()
            require(row, "Meja tidak ditemukan.")
            members, state = row
            if a.action == "join" and uid not in members:
                require(
                    not guest and state.get("lobby"),
                    "Meja tertutup atau sesi berakhir.",
                )
                members.append(uid)
                state["names"].append(name)
                if len(members) == state["rules"]["players"]:
                    state = create(state["rules"], state["names"], len(members))
                dirty = True
            require(uid in members, "Sesi berakhir. Silakan masuk kembali.")
        seat = members.index(uid)
        owner = seat == 0 and not guest and not state.get("local")
        if a.action == "stop":
            require(
                owner and not state.get("done"),
                "Hanya pemilik dapat menghentikan permainan aktif.",
            )
            state.update(
                done=True,
                stopped=True,
                lobby=False,
                results=["Dihentikan"] * len(state["names"]),
            )
            dirty = True
        if state.get("stopped"):
            data = {
                "done": True,
                "stopped": True,
                "names": state["names"],
                "history": [],
                "hand": [],
            }
        elif state.get("lobby"):
            data = {
                "lobby": True,
                "names": state["names"],
                "players": state["rules"]["players"],
            }
        else:
            if not dirty:
                dirty = auto_turn(state)
            if state.get("local"):
                seat = state["turn"]
            if not dirty:
                if a.action == "open":
                    require(
                        state.get("local") and a.version == len(state["history"]),
                        "Giliran berubah.",
                    )
                    state["opened_version"] = a.version
                    dirty = True
                if state.get("local") and a.action in ("arrange", "hint", "play", "inherit"):
                    require(
                        state.get("opened_version") == len(state["history"]),
                        "Buka kartu terlebih dahulu.",
                    )
                if a.action == "arrange":
                    require(
                        not state["done"]
                        and a.version == len(state["history"])
                        and sorted(a.order) == sorted(state["hands"][seat]),
                        "Susunan kartu tidak cocok.",
                    )
                    state["hands"][seat] = a.order
                    dirty = True
                if a.action in ("play", "hint", "inherit"):
                    require(
                        not state["done"]
                        and a.version == len(state["history"])
                        and state["turn"] == seat,
                        "Giliran sudah berubah.",
                    )
                    if a.action == "inherit":
                        inherit(state, seat, a.target)
                    elif a.action == "hint":
                        require(not state.get("waris"), "Pilih pembuka putaran berikutnya.")
                        return {
                            "hint": hint(
                                state["hands"][seat],
                                state["top"],
                                {**state["rules"], "level": "medium"},
                                a.offset,
                                bool(state.get("reactions")),
                            )
                        }
                    else:
                        play(state, seat, a.moves, a.sign)
                    dirty = True
            if state.get("local"):
                seat = state["turn"]
            data = view(
                state,
                seat,
                reveal=a.action in ("open", "arrange")
                and a.version == len(state["history"]),
            )
        if dirty:
            save(conn, code, members, state)
        return dict(code=code, owner=owner, **data)

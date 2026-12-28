"""Meja tujuh akun di PostgreSQL sementara."""
import asyncio
import os
import secrets
from unittest.mock import patch

import pytest


@pytest.mark.skipif(not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL khusus uji")
def test_shared_table_private_views(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", os.environ["CAPSAH_TEST_DATABASE"])
    from sqlalchemy import text

    from app import main
    from app.database import db
    from app.rooms import process

    players = [(secrets.token_hex(), f"P{i}") for i in range(7)]
    rules = main.Rules(players=7, decks=3, first=0)
    code = process(players[0], main.Action(action="room", rules=rules))["code"]

    def act(player, action):
        return process(player, main.Action(action=action, code=code))

    async def check():
        feed = main.TableFeed()
        with patch.object(main, "read_table", wraps=main.read_table) as read:
            snapshots = await asyncio.gather(*(feed.snapshot(code, uid) for uid, _ in players))
            assert read.call_count == 1
            cards = set()
            for seat, (marker, snapshot) in enumerate(snapshots):
                assert snapshot == act(players[seat], "read")
                assert snapshot["me"] == seat and "hands" not in snapshot
                assert len(snapshot["hand"]) == 23
                assert cards.isdisjoint(snapshot["hand"])
                cards.update(snapshot["hand"])
                assert (await feed.snapshot(code, players[seat][0], marker))[1] is None
            with pytest.raises(ValueError, match="Sesi"):
                await feed.snapshot(code, "outsider")
            feed.revision += 1
            assert (await feed.snapshot(code, players[0][0], snapshots[0][0]))[1] is None
            assert read.call_count == 2

            # Tanpa perubahan, tidak perlu memuat JSONB atau mengunci ulang.
            uid = players[0][0]
            stamp = feed.stamp
            assert stamp is not None
            assert main.read_table(code, uid, stamp) is None
            with pytest.raises(ValueError, match="Sesi"):
                main.read_table(code, "outsider", stamp)

            # Perubahan proses lain tidak menaikkan revision pada feed lokal.
            process(players[1], main.Action(action="chat", code=code, message="Tes"))
            feed.expires = 0
            _, changed = await feed.snapshot(code, uid, snapshots[0][0])
            assert changed["chat"][-1]["text"] == "Tes"
            assert changed["version"] == snapshots[0][1]["version"]
            assert changed["hand"] == snapshots[0][1]["hand"]
            assert feed.stamp != stamp

    try:
        for player in players[1:]:
            act(player, "join")
        for player in players:
            act(player, "ready")
        asyncio.run(check())
    finally:
        with db.begin() as conn:
            conn.execute(text("DELETE FROM rooms WHERE code=:code"), {"code": code})


def test_session_retry(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock

    import httpx

    monkeypatch.setenv("DATABASE_URL", os.getenv("CAPSAH_TEST_DATABASE", "postgresql+psycopg://localhost/test"))
    from app.main import session_get

    request = SimpleNamespace(headers={"host": "localhost"})
    client = SimpleNamespace(get=AsyncMock())
    client.get.side_effect = [httpx.ReadTimeout("test"), httpx.Response(200)]
    assert asyncio.run(session_get(client, "/session", request)).status_code == 200
    assert client.get.await_count == 2
    client.get.reset_mock()
    client.get.side_effect = [httpx.Response(403)]
    assert asyncio.run(session_get(client, "/session", request)).status_code == 403
    assert client.get.await_count == 1


def test_shared_client_isolates_sessions_and_rechecks_permissions(monkeypatch):
    from types import SimpleNamespace

    import httpx

    monkeypatch.setenv("DATABASE_URL", os.getenv("CAPSAH_TEST_DATABASE", "postgresql+psycopg://localhost/test"))
    from app import main

    monkeypatch.setattr(main, "SESSION", "http://backend/session")
    permissions = [{"feature": "capsah", "action": "read"}]

    async def fake_backend(self, request):
        cookie = request.headers["cookie"]
        assert cookie in ("user=alice", "user=bob")
        who = cookie.split("=")[1]
        await asyncio.sleep(0)
        return httpx.Response(
            200,
            headers={"Set-Cookie": f"session={who}; Path=/"},
            json={"user": {"user_id": who, "username": who}}
            if request.url.path == "/session" else permissions,
        )

    monkeypatch.setattr(httpx.AsyncHTTPTransport, "handle_async_request", fake_backend)

    async def check():
        async with main.lifespan(main.app) as state:
            client = state["session_client"]

            def player(who):
                return SimpleNamespace(
                    cookies={"user": who}, state=SimpleNamespace(**state),
                    headers={"cookie": f"user={who}", "host": "localhost"},
                )

            users = await asyncio.gather(*(main.identity(player(n)) for n in ["alice", "bob"]))
            assert users == [("alice", "alice"), ("bob", "bob")]
            assert not client.cookies
            permissions.clear()
            with pytest.raises(main.HTTPException) as error:
                await main.identity(player("alice"))
            assert error.value.status_code == 403
        assert client.is_closed

    asyncio.run(check())

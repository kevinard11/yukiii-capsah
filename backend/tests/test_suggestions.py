import os
import secrets
from contextlib import ExitStack

import httpx
import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.skipif(
    not os.getenv("CAPSAH_TEST_DATABASE"), reason="Perlu PostgreSQL uji"
)


@pytest.fixture
def clients():
    with ExitStack() as stack:
        yield stack


def test_private_suggestions_and_moderation(monkeypatch, clients):
    from sqlalchemy import text

    from app import main
    from app.database import db

    monkeypatch.setattr(main, "SESSION", "http://backend/session")

    async def session(client, url, *, headers):
        role = headers["cookie"].split("account=")[1].split(";")[0]
        if url.endswith("/session"):
            return httpx.Response(
                200,
                json={
                    "user": {
                        "user_id": role,
                        "username": "admin",
                        "role": {"role_name": role},
                    }
                },
            )
        return httpx.Response(200, json=[{"feature": "capsah", "action": "read"}])

    monkeypatch.setattr(httpx.AsyncClient, "get", session)

    def player(role=None):
        c = TestClient(
            main.app,
            headers={"Origin": "http://localhost"},
            base_url="http://localhost",
        )
        if role:
            c.cookies.set("account", role)
        return clients.enter_context(c)

    def call(c, action="list", status=200, **kwargs):
        response = c.post(main.API + "/suggestions", json={"action": action, **kwargs})
        assert response.status_code == status, response.text
        return response.json()

    guest, other, member, admin = player(), player(), player("user"), player("admin")
    msg = secrets.token_hex()
    item = call(guest, "send", message=msg)["items"][0]
    assert not call(other)["items"] and item in call(guest)["items"]
    assert item not in call(member)["items"]
    assert (
        call(member, "send", message=msg + " own")["items"][0]["message"]
        == msg + " own"
    )
    for c in [member, other, guest]:
        call(c, scope="open", status=403)
        call(c, admin=True, status=422)
        for op in ("star", "unstar", "complete", "delete"):
            call(c, op, id=item["id"], status=403)
    call(guest, "send", message="  ", status=400)
    call(admin, "star", id=item["id"])
    assert any(
        x["message"] == msg and x["favorite"]
        for x in call(admin, scope="favorites")["items"]
    )
    assert not call(guest)["items"][0]["favorite"]
    call(admin, "unstar", id=item["id"])
    call(admin, "complete", id=item["id"])
    assert call(guest)["items"][0]["completed"]
    assert any(x["message"] == msg for x in call(admin, scope="done")["items"])
    assert not any(x["message"] == msg for x in call(admin, scope="open")["items"])
    second = call(guest, "send", message="hapus")["items"][0]["id"]
    call(admin, "delete", id=second)
    call(admin, "complete", id=second, status=404)
    assert len(call(guest)["items"]) == 1
    with db.connect() as conn:
        assert conn.scalar(
            text("SELECT is_delete FROM suggestions WHERE id=:id"), {"id": second}
        )
    for _ in range(3):
        call(guest, "send", message="uji")
    call(guest, "send", message="uji", status=429)

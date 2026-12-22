"""Saran tidak masuk state meja, riwayat permainan atau siaran WebSocket."""

from hashlib import sha256
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text


class SuggestionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["list", "send", "star", "unstar", "complete", "delete"]
    scope: Literal["mine", "open", "favorites", "done"] = "mine"
    message: str = Field("", max_length=1000)
    id: int | None = Field(None, gt=0, le=2**63 - 1)
    before: int | None = Field(None, gt=0, le=2**63 - 1)


def suggestions(db, user, admin, body):
    uid, name = user
    guest = uid.startswith("guest-")
    # Cookie tamu juga memberi akses ke permainan. Jangan simpan nilainya di saran.
    author = "guest:" + sha256(uid.encode()).hexdigest() if guest else uid
    admin = admin and not guest
    mine = body.scope == "mine"
    if not admin and (not mine or body.action not in ("list", "send")):
        raise HTTPException(403, "Hanya admin yang dapat mengelola saran.")
    with db.begin() as conn:
        if body.action == "send":
            message = body.message.strip()
            if not message or "\x00" in message:
                raise HTTPException(400, "Tuliskan saran terlebih dahulu.")
            # Batasi kiriman beruntun dari identitas yang sama, termasuk dari beberapa tab.
            conn.execute(
                text("SELECT pg_advisory_xact_lock(hashtext(:author))"),
                {"author": author},
            )
            recent = conn.scalar(
                text("""SELECT count(*) FROM suggestions
                WHERE author=:author AND created_at > now() - interval '1 minute'"""),
                {"author": author},
            )
            if recent >= 5:
                raise HTTPException(429, "Tunggu satu menit sebelum mengirim lagi.")
            conn.execute(
                text("""INSERT INTO suggestions (author,nickname,message)
                VALUES (:author,:name,:message)"""),
                {
                    "author": author,
                    "name": "Tamu" if guest else name,
                    "message": message,
                },
            )
        elif body.action != "list":
            result = conn.execute(
                text("""UPDATE suggestions
                SET favorite=CASE WHEN :action='star' THEN true WHEN :action='unstar' THEN false ELSE favorite END,
                    completed=(:action='complete'), is_delete=(:action='delete')
                WHERE id=:id AND NOT is_delete AND NOT completed"""),
                {"action": body.action, "id": body.id},
            )
            if not result.rowcount:
                raise HTTPException(404, "Saran sudah diproses atau tidak ditemukan.")
        rows = (
            conn.execute(
                text("""SELECT id,message,created_at,completed,
            CASE WHEN :mine THEN false ELSE favorite END AS favorite,
            CASE WHEN :mine THEN NULL ELSE nickname END AS nickname
            FROM suggestions WHERE NOT is_delete
            AND ((:mine AND author=:author) OR (NOT :mine AND completed=:done))
            AND (NOT :stars OR favorite) AND id < :before
            ORDER BY id DESC LIMIT 21"""),
                {
                    "mine": mine,
                    "author": author,
                    "done": body.scope == "done",
                    "stars": body.scope == "favorites",
                    "before": body.before or 2**63 - 1,
                },
            )
            .mappings()
            .all()
        )
        return {
            "admin": admin,
            "guest": guest,
            "items": [dict(row) for row in rows[:20]],
            "more": len(rows) > 20,
        }

"""Satu transaksi per aksi. ID pemain berasal dari sesi KevInside atau cookie tamu."""

import asyncio
import hashlib
import json
import os
import secrets
import time
from contextlib import asynccontextmanager
from http.cookiejar import CookieJar, DefaultCookiePolicy
from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

import httpx
from fastapi import (
    FastAPI,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from sqlalchemy import text
from starlette.concurrency import run_in_threadpool

from .database import db
from .rooms import process, read_table, seat_view
from .suggestions import SuggestionRequest, suggestions


class RejectCookies(DefaultCookiePolicy):
    # Koneksi boleh dipakai ulang, tetapi cookie hanya berasal dari permintaan pemain.
    def set_ok(self, cookie, request):
        return False


@asynccontextmanager
async def lifespan(app):
    async with httpx.AsyncClient(
        timeout=3,
        trust_env=False,
        cookies=CookieJar(policy=RejectCookies()),
        limits=httpx.Limits(max_connections=100, max_keepalive_connections=10),
    ) as client:
        yield {"session_client": client}


app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
API = "/api/capsah-banting"
SESSION = os.getenv("SESSION_URL")
guest_cookie = "capsah_guest"


class Rules(BaseModel):
    players: int = Field(4, ge=2, le=10)
    decks: int = Field(1, ge=1, le=3)
    excluded: list[int] = Field(default_factory=list, max_length=162)
    auto: bool = True
    random_discard: bool = False
    left: bool = False
    first: int = -1
    shuffle: bool = False
    seats: list[int] = Field(default_factory=list, max_length=10)
    bomb: bool = True
    royal_bomb: bool = False
    waris: bool = False
    offer_mode: Literal["auto", "show"] = "auto"
    charity: bool = True
    no_two: bool = True
    seconds: int = Field(0, ge=0, le=180)
    timeout_action: Literal["skip", "auto"] = "skip"
    level: Literal["easy", "medium", "hard", "expert"] = "medium"


class Action(BaseModel):
    action: Literal[
        "list",
        "new",
        "room",
        "join",
        "play",
        "play_offer",
        "offer",
        "cancel_offer",
        "accept",
        "reject",
        "inherit",
        "read",
        "hint",
        "local",
        "open",
        "stop",
        "club_list",
        "club_create",
        "club_request",
        "club_delete",
        "club_approve",
        "club_reject",
        "kick",
        "vote",
        "arrange",
        "group",
        "ready",
        "chat",
        "skip",
    ]
    first_member: str = Field("", max_length=24)
    club: str = Field("", max_length=12)
    ticket: str = Field("", max_length=32)
    title: str = Field("", max_length=40)
    agree: bool | None = Field(None, strict=True)
    message: str = Field("", max_length=180)
    sticker: Literal["", "👏", "😂", "🔥", "😮", "🤝", "😎"] = ""
    group: int = Field(0, ge=0, le=81, strict=True)
    names: list[str] = Field(default_factory=list, max_length=10)
    regroup: list[int] = Field(default_factory=list, max_length=81)
    order: list[int] = Field(default_factory=list, max_length=81)
    offset: int = Field(0, ge=0)
    code: str = Field("", max_length=32)
    rules: Rules = Field(default_factory=Rules)
    moves: list[tuple[int, int]] = Field(default_factory=list, max_length=5)
    version: int = -1
    sign: int | None = None
    target: int | None = Field(None, ge=0, le=9, strict=True)


def origin_ok(req):
    origin = req.headers.get("origin", "")
    return bool(
        origin
        and urlsplit(origin).netloc == req.headers.get("host")
        and (
            origin.startswith("https://")
            or urlsplit(origin).hostname in ("localhost", "127.0.0.1")
        )
    )


async def session_get(client, url, req):
    # Coba sekali lagi untuk gangguan sementara. Jangan ulang penolakan izin.
    headers = {"cookie": req.headers.get("cookie", ""), "host": req.headers["host"]}
    for attempt in range(2):
        try:
            response = await client.get(url, headers=headers)
            if response.status_code < 500:
                return response
        except httpx.TransportError:
            pass
        if not attempt:
            await asyncio.sleep(0.35)
    raise HTTPException(503, "Pemeriksaan sesi belum tersedia.")


async def identity(req):
    if SESSION and any(k != guest_cookie for k in req.cookies):
        try:
            client = req.state.session_client
            res = await session_get(client, SESSION, req)
            if res.status_code == 200:
                permissions = await session_get(
                    client, SESSION.rsplit("/", 1)[0] + "/api/rbac/me", req
                )
                if permissions.status_code != 200 or not any(
                    i["feature"] == "capsah" and i["action"] == "read"
                    for i in permissions.json()
                ):
                    raise HTTPException(403, "Akun belum memiliki izin Capsah.")
                user = res.json()["user"]
                req.state.capsah_admin = (user.get("role") or {}).get("role_name") == "admin"
                return str(user["user_id"]), user["username"]
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            raise HTTPException(503, "Respons sesi tidak valid.") from exc
    token = req.cookies.get(guest_cookie)
    return "guest-" + (token or secrets.token_hex(24)), "Anda"


@app.get("/api/health")
@app.get(API + "/health")
def health():
    with db.connect() as conn:
        conn.execute(text("SELECT 1"))
    return {"status": "ok"}


async def request_user(req: Request, res: Response):
    if not origin_ok(req):
        raise HTTPException(403, "Origin tidak sesuai.")
    user = await identity(req)
    if user[0].startswith("guest-") and guest_cookie not in req.cookies:
        res.set_cookie(
            guest_cookie,
            user[0][6:],
            httponly=True,
            samesite="strict",
            secure=req.headers["origin"].startswith("https://"),
        )
    return user


@app.post(API + "/suggestions")
async def feedback(req: Request, res: Response, body: SuggestionRequest):
    user = await request_user(req, res)
    res.headers["Cache-Control"] = "no-store"
    return await run_in_threadpool(
        suggestions, db, user, getattr(req.state, "capsah_admin", False), body
    )


@app.post(API)
async def action(req: Request, res: Response, a: Action):
    user = await request_user(req, res)
    try:
        result = await run_in_threadpool(process, user, a)
        if a.code in tables and a.action not in ("read", "hint"):
            tables[a.code].revision += 1
        return result
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


class TableFeed:
    """Satu pembacaan per meja per proses, tanpa menyalin riwayat per koneksi."""

    def __init__(self):
        self.lock = asyncio.Lock()
        self.connections = 0
        self.revision = 0
        self.loaded = -1
        self.expires = 0
        self.table = None
        self.stamp = None
        self.generation = 0

    async def snapshot(self, code, uid, previous=None):
        async with self.lock:
            if self.loaded != self.revision or time.monotonic() >= self.expires:
                revision = self.revision
                # Aksi lokal memaksa pembacaan penuh. Saat sepi cukup cek versi baris.
                stamp = self.stamp if self.loaded == revision else None
                result = await run_in_threadpool(read_table, code, uid, stamp)
                if result is not None:
                    members, state, self.stamp = result
                    current = members, state
                    if current != self.table:
                        self.table = current
                        self.generation += 1
                self.loaded = revision
                self.expires = time.monotonic() + 0.7
            table = self.table
            generation = self.generation
        # Nomor perubahan bersifat internal dan terkait akun, bukan versi langkah.
        marker = (uid, generation)
        if previous == marker:
            return marker, None
        return marker, await run_in_threadpool(seat_view, code, uid, *table)


tables: dict[str, TableFeed] = {}


@app.websocket("/ws/capsah-banting/{code}")
async def stream(ws: WebSocket, code: str):
    if not origin_ok(ws) or len(code) != 10:
        await ws.close()
        return
    try:
        user = await identity(ws)
    except HTTPException:
        await ws.close()
        return
    await ws.accept()
    refresh = time.monotonic() + 15
    feed = tables.setdefault(code, TableFeed())
    feed.connections += 1
    last = marker = None
    try:
        while True:
            if time.monotonic() >= refresh:
                refreshed = await identity(ws)
                if refreshed[0] != user[0]:
                    await ws.close(code=1008)
                    return
                refresh = time.monotonic() + 15
            marker, snapshot = await feed.snapshot(code, user[0], marker)
            if snapshot is not None:
                done = snapshot.get("done")
                payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":"))
                digest = hashlib.blake2s(payload.encode()).digest()
                if digest != last:
                    await ws.send_text(payload)
                    last = digest
                del snapshot, payload
                if done:
                    break
            try:
                msg = await asyncio.wait_for(ws.receive(), timeout=0.8)
                if msg["type"] == "websocket.disconnect":
                    break
            except TimeoutError:
                pass
    except WebSocketDisconnect:
        return
    except (ValueError, HTTPException) as exc:
        await ws.close(code=1013 if getattr(exc, "status_code", 0) == 503 else 1008)
    finally:
        feed.connections -= 1
        if not feed.connections:
            tables.pop(code, None)


if Path("dist").is_dir():
    app.mount("/apps/capsah-banting", StaticFiles(directory="dist", html=True))
    app.mount("/", StaticFiles(directory="dist", html=True))

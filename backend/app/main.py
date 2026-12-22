"""Satu transaksi per aksi. ID pemain berasal dari sesi KevInside atau cookie tamu."""

import asyncio
import os
import secrets
import time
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
from starlette.concurrency import run_in_threadpool

from .rooms import db, process, text
from .suggestions import SuggestionRequest, suggestions

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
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
    waris: bool = False
    offer_mode: Literal["auto", "show"] = "auto"
    charity: bool = True
    no_two: bool = True
    seconds: int = Field(0, ge=0, le=180)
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


async def identity(req):
    if SESSION and any(k != guest_cookie for k in req.cookies):
        try:
            async with httpx.AsyncClient(timeout=3, trust_env=False) as client:
                res = await client.get(
                    SESSION,
                    headers={
                        "cookie": req.headers.get("cookie", ""),
                        "host": req.headers["host"],
                    },
                )
                if res.status_code == 200:
                    permissions = await client.get(
                        SESSION.rsplit("/", 1)[0] + "/api/rbac/me",
                        headers={
                            "cookie": req.headers.get("cookie", ""),
                            "host": req.headers["host"],
                        },
                    )
                    if permissions.status_code != 200 or not any(
                        i["feature"] == "capsah" and i["action"] == "read"
                        for i in permissions.json()
                    ):
                        raise HTTPException(403, "Akun belum memiliki izin Capsah.")
            if res.status_code == 200:
                user = res.json()["user"]
                req.state.capsah_admin = (user.get("role") or {}).get("role_name") == "admin"
                return str(user["user_id"]), user["username"]
        except (httpx.HTTPError, KeyError, ValueError):
            pass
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
        return await run_in_threadpool(process, user, a)
    except ValueError as e:
        raise HTTPException(400, str(e)) from e


@app.websocket("/ws/capsah-banting/{code}")
async def stream(ws: WebSocket, code: str):
    if not origin_ok(ws) or len(code) != 10:
        await ws.close()
        return
    user = await identity(ws)
    await ws.accept()
    refresh = time.monotonic() + 15
    last = None
    try:
        while True:
            if time.monotonic() >= refresh:
                user = await identity(ws)
                refresh = time.monotonic() + 15
            snapshot = await run_in_threadpool(
                process, user, Action(action="read", code=code)
            )
            if snapshot != last:
                await ws.send_json(snapshot)
                last = snapshot
            if snapshot.get("done"):
                break
            try:
                msg = await asyncio.wait_for(ws.receive(), timeout=0.8)
                if msg["type"] == "websocket.disconnect":
                    break
            except TimeoutError:
                pass
    except (WebSocketDisconnect, ValueError, HTTPException):
        return


if Path("dist").is_dir():
    app.mount("/apps/capsah-banting", StaticFiles(directory="dist", html=True))
    app.mount("/", StaticFiles(directory="dist", html=True))

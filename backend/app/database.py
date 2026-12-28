"""Satu pool per proses, dipakai bersama HTTP dan WebSocket."""

import os

from sqlalchemy import create_engine

db = create_engine(
    os.environ["DATABASE_URL"], pool_size=4, max_overflow=2, pool_pre_ping=True
)

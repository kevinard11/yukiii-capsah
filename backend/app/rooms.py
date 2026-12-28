"""Hubungkan layanan ruang ke PostgreSQL saat aplikasi dimuat."""
from functools import partial

from .database import db
from .room_repository import room_transaction
from .room_service import RoomService, seat_view

__all__ = ["process", "read_table", "seat_view"]

service = RoomService(partial(room_transaction, db))
process = service.process
read_table = service.read_table

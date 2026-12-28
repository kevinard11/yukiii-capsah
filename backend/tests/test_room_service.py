"""Layanan ruang dapat diuji tanpa koneksi maupun konfigurasi PostgreSQL."""

from contextlib import nullcontext
from types import SimpleNamespace
from unittest.mock import create_autospec

import pytest

from app.room_service import RoomRepository, RoomService


def test_guest_list_never_reads_clubs_or_ranking():
    repo = create_autospec(RoomRepository, instance=True)
    repo.recent.return_value = [{"code": "private"}]
    service = RoomService(lambda: nullcontext(repo))
    result = service.process(("guest-123", "Tamu"), SimpleNamespace(action="list"))
    repo.recent.assert_called_once_with("guest-123")
    repo.clubs_for.assert_not_called()
    repo.leaderboard.assert_not_called()
    assert result["games"] == repo.recent.return_value
    assert result["ranking"] == result["clubs"] == []


def test_non_member_cannot_trigger_updates():
    repo = create_autospec(RoomRepository, instance=True)
    repo.lock_room.return_value = (["member"], {}, "1")
    service = RoomService(lambda: nullcontext(repo))
    with pytest.raises(ValueError, match="Sesi berakhir"):
        service.read_table("room", "outsider")
    repo.lock_room.assert_called_once_with("room")
    repo.award.assert_not_called()
    repo.save.assert_not_called()


@pytest.mark.parametrize("changes", [
    {"preparing": 30}, {"deadline": 42}, {"ballot": {"until": 100}}, {"turn": 1}
])
def test_ticks_never_reuse_static_snapshot(monkeypatch, changes):
    from app import room_service

    repo = create_autospec(RoomRepository, instance=True)
    state = {"done": False, "turn": 0, "humans": 1, **changes}
    repo.lock_room.return_value = (["member"], state, "17")
    monkeypatch.setattr(room_service, "tick", lambda game: False)
    service = RoomService(lambda: nullcontext(repo))
    assert service.read_table("room", "member")[2] is None

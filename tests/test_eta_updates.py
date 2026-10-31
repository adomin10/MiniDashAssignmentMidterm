"""The stored ETA is recomputed on every applied status change (Slice 7)."""

import sqlite3
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.db import connect
from src.repository import tracking as tracking_repo
from src.services import tracking as tracking_service

ORDER = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}], "address": "1 A St"}

# Restaurant 1 (prep 20) is at 40.7158, -73.9970. 0.036 degrees due north, along the meridian:
# 6371 * pi/180 * 0.036 = 4.003 -> 4.00 km -> 12 travel minutes (design.md worked example).
FOUR_KM_ORDER = {**ORDER, "delivery_lat": 40.7518, "delivery_lng": -73.9970}


def at(hour: int, minute: int) -> datetime:
    return datetime(2026, 10, 30, hour, minute, tzinfo=UTC)


class MovableClock:
    """A clock that stays at one time until the test moves it."""

    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def stored_eta(db_path: str) -> str | None:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(
            "SELECT estimated_arrival_at FROM order_tracking WHERE order_id = 1"
        ).fetchone()[0]
    finally:
        conn.close()


@pytest.fixture
def clock():
    return MovableClock(at(12, 0))


@pytest.fixture
def moving_client(db_path, clock):
    with TestClient(create_app(db_path=db_path, clock=clock)) as test_client:
        yield test_client


def test_trk13_worked_example(moving_client, clock):
    placed = moving_client.post("/orders", json=FOUR_KM_ORDER).json()
    assert placed["estimated_arrival_at"] == "2026-10-30T12:32:00Z"  # 12:00 + 20 + 12

    for time, status, expected_eta in [
        (at(12, 5), "PREPARING", "2026-10-30T12:37:00Z"),  # 12:05 + 20 prep + 12 travel
        (at(12, 25), "READY", "2026-10-30T12:42:00Z"),  # 12:25 + 5 pickup wait + 12 travel
        (at(12, 31), "PICKED_UP", "2026-10-30T12:43:00Z"),  # 12:31 + 12 travel
        (at(12, 44), "DELIVERED", None),  # arrived
    ]:
        clock.now = time
        response = moving_client.patch("/orders/1/status", json={"status": status})
        assert response.status_code == 200
        assert response.json()["estimated_arrival_at"] == expected_eta
        assert moving_client.get("/orders/1").json()["estimated_arrival_at"] == expected_eta


def test_trk17_cancel_clears_eta(moving_client, clock, db_path):
    moving_client.post("/orders", json=ORDER)
    assert stored_eta(db_path) == "2026-10-30T12:29:00+00:00"

    clock.now = at(12, 3)
    response = moving_client.patch("/orders/1/status", json={"status": "CANCELLED"})

    assert response.status_code == 200
    assert response.json()["estimated_arrival_at"] is None
    assert stored_eta(db_path) is None


@pytest.mark.parametrize("target", ["PICKED_UP", "PLACED", "CANCELLED"])
def test_trk03_rejected_change_keeps_stored_eta(moving_client, clock, db_path, target):
    moving_client.post("/orders", json=ORDER)
    clock.now = at(12, 5)
    moving_client.patch("/orders/1/status", json={"status": "PREPARING"})
    assert stored_eta(db_path) == "2026-10-30T12:34:00+00:00"  # 12:05 + 20 + 9

    clock.now = at(12, 10)  # a recompute now would give a different time
    response = moving_client.patch("/orders/1/status", json={"status": target})

    assert response.status_code == 409
    assert stored_eta(db_path) == "2026-10-30T12:34:00+00:00"


def test_trk08_failed_history_write_keeps_eta(moving_client, db_path, monkeypatch):
    moving_client.post("/orders", json=ORDER)  # ETA 12:29

    def broken_add_history(*args):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(tracking_repo, "add_history", broken_add_history)
    conn = connect(db_path)
    try:
        with pytest.raises(sqlite3.OperationalError):
            tracking_service.change_status(conn, lambda: at(12, 5), 1, "PREPARING")
    finally:
        conn.close()

    assert stored_eta(db_path) == "2026-10-30T12:29:00+00:00"  # not 12:34

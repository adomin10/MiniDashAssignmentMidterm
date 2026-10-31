"""PATCH /orders/{id}/status goes through the status flow and records history (Slice 6)."""

import sqlite3
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from src.app import create_app
from src.db import connect
from src.repository import tracking as tracking_repo
from src.services import tracking as tracking_service

ORDER = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}], "address": "1 A St"}


def at(hour: int, minute: int) -> datetime:
    return datetime(2026, 10, 30, hour, minute, tzinfo=UTC)


class MovableClock:
    """A clock that stays at one time until the test moves it."""

    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def fetch(db_path: str, sql: str) -> list[tuple]:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def snapshot(db_path: str) -> tuple:
    """Everything a status change could touch for order 1: status, history, tracking row."""
    return (
        fetch(db_path, "SELECT status FROM orders WHERE id = 1"),
        fetch(db_path, "SELECT * FROM order_status_history WHERE order_id = 1 ORDER BY id"),
        fetch(db_path, "SELECT * FROM order_tracking WHERE order_id = 1"),
    )


def place_and_move(client: TestClient, *statuses: str) -> None:
    """Place order 1, then apply each status in turn (each must be allowed)."""
    assert client.post("/orders", json=ORDER).status_code == 201
    for status in statuses:
        assert client.patch("/orders/1/status", json={"status": status}).status_code == 200


TO_DELIVERED = ("PREPARING", "READY", "PICKED_UP", "DELIVERED")


def test_trk02_each_allowed_transition_appends_history(db_path):
    clock = MovableClock(at(12, 0))
    with TestClient(create_app(db_path=db_path, clock=clock)) as client:
        client.post("/orders", json=ORDER)  # order 1, placed 12:00
        for time, status in [
            (at(12, 5), "PREPARING"),
            (at(12, 25), "READY"),
            (at(12, 31), "PICKED_UP"),
            (at(12, 44), "DELIVERED"),
        ]:
            clock.now = time
            response = client.patch("/orders/1/status", json={"status": status})
            assert response.status_code == 200
            assert response.json()["status"] == status

        clock.now = at(12, 50)
        client.post("/orders", json=ORDER)  # order 2, placed 12:50
        clock.now = at(12, 52)
        response = client.patch("/orders/2/status", json={"status": "CANCELLED"})
        assert response.status_code == 200
        assert response.json()["status"] == "CANCELLED"

    assert fetch(db_path, "SELECT order_id, status, changed_at FROM order_status_history") == [
        (1, "PLACED", "2026-10-30T12:00:00+00:00"),
        (1, "PREPARING", "2026-10-30T12:05:00+00:00"),
        (1, "READY", "2026-10-30T12:25:00+00:00"),
        (1, "PICKED_UP", "2026-10-30T12:31:00+00:00"),
        (1, "DELIVERED", "2026-10-30T12:44:00+00:00"),
        (2, "PLACED", "2026-10-30T12:50:00+00:00"),
        (2, "CANCELLED", "2026-10-30T12:52:00+00:00"),
    ]


@pytest.mark.parametrize(
    ("moves", "target"),
    [
        ((), "PLACED"),  # same status
        ((), "READY"),  # skips PREPARING
        ((), "PICKED_UP"),  # driver before the food is cooked
        (("PREPARING",), "PICKED_UP"),  # driver before READY
        (("PREPARING",), "PLACED"),  # backwards
        (("PREPARING", "READY"), "PREPARING"),  # backwards
        (("PREPARING", "READY", "PICKED_UP"), "PICKED_UP"),  # same status
        (TO_DELIVERED, "PICKED_UP"),  # out of a terminal status
        (TO_DELIVERED, "DELIVERED"),
        (TO_DELIVERED, "CANCELLED"),
        (("CANCELLED",), "PLACED"),
        (("CANCELLED",), "PREPARING"),
        (("CANCELLED",), "CANCELLED"),
    ],
)
def test_trk03_invalid_transitions_change_nothing(client, db_path, moves, target):
    place_and_move(client, *moves)
    before = snapshot(db_path)

    response = client.patch("/orders/1/status", json={"status": target})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_TRANSITION"
    assert snapshot(db_path) == before


@pytest.mark.parametrize(
    "moves",
    [("PREPARING",), ("PREPARING", "READY"), ("PREPARING", "READY", "PICKED_UP")],
    ids=["PREPARING", "READY", "PICKED_UP"],
)
def test_trk04_cancel_after_preparing_returns_409_with_customer_message(client, db_path, moves):
    place_and_move(client, *moves)
    before = snapshot(db_path)

    response = client.patch("/orders/1/status", json={"status": "CANCELLED"})

    assert response.status_code == 409
    assert response.json()["error"] == {
        "code": "CANCEL_NOT_ALLOWED",
        "message": "Order 1 can no longer be cancelled. The restaurant has already started on it"
        f" (current status: {moves[-1]}).",
    }
    assert snapshot(db_path) == before


@pytest.mark.parametrize("value", ["SHIPPED", "placed", "", " PLACED"])
def test_trk05_unknown_status_is_422_and_changes_nothing(client, db_path, value):
    place_and_move(client)
    before = snapshot(db_path)

    response = client.patch("/orders/1/status", json={"status": value})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNKNOWN_STATUS"
    assert snapshot(db_path) == before


def test_trk05_unknown_status_is_checked_before_order_lookup(client):
    response = client.patch("/orders/999/status", json={"status": "SHIPPED"})

    assert response.status_code == 422  # not 404: the status is checked first
    assert response.json()["error"]["code"] == "UNKNOWN_STATUS"


def test_trk06_patch_unknown_order_is_404(client, count_rows):
    response = client.patch("/orders/999/status", json={"status": "PREPARING"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"
    assert count_rows("order_status_history") == 0


def test_trk07_stale_read_loses_the_race(client, db_path, monkeypatch):
    place_and_move(client, "PREPARING")  # another request already moved it to PREPARING
    before = snapshot(db_path)
    # This request read the order before that change landed, so it still sees PLACED.
    real_read = tracking_repo.get_order_for_tracking
    monkeypatch.setattr(
        tracking_repo,
        "get_order_for_tracking",
        lambda conn, oid: {**real_read(conn, oid), "status": "PLACED"},
    )

    response = client.patch("/orders/1/status", json={"status": "PREPARING"})

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "INVALID_TRANSITION"
    assert snapshot(db_path) == before  # no second PREPARING history entry


def test_trk08_failed_history_write_rolls_back_status(client, db_path, monkeypatch):
    place_and_move(client)
    before = snapshot(db_path)

    def broken_add_history(*args):
        raise sqlite3.OperationalError("disk I/O error")

    monkeypatch.setattr(tracking_repo, "add_history", broken_add_history)
    conn = connect(db_path)
    try:
        with pytest.raises(sqlite3.OperationalError):
            tracking_service.change_status(conn, lambda: at(12, 5), 1, "PREPARING")
    finally:
        conn.close()

    assert snapshot(db_path) == before  # the status update was rolled back too

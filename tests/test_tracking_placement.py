"""Tracking starts when an order is placed: PLACED history entry and first ETA (Slice 4)."""

import sqlite3
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from src.app import create_app

# Restaurant 1 (prep 20) item 1, restaurant 5 (prep 12) item 13.
ORDER_R1 = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}], "address": "1 A St"}
ORDER_R5 = {"restaurant_id": 5, "items": [{"menu_item_id": 13, "quantity": 1}], "address": "1 A St"}


def fetch(db_path: str, sql: str) -> list[tuple]:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def test_trk01_new_order_has_one_placed_history_entry(client, db_path):
    response = client.post("/orders", json=ORDER_R1)

    assert response.status_code == 201
    assert response.json()["status"] == "PLACED"
    assert fetch(db_path, "SELECT order_id, status, changed_at FROM order_status_history") == [
        (1, "PLACED", "2026-10-30T12:00:00+00:00")
    ]


@pytest.mark.parametrize(
    ("order", "expected_eta"),
    [
        (ORDER_R1, "2026-10-30T12:29:00Z"),  # 12:00 + 20 prep + 9 travel
        (ORDER_R5, "2026-10-30T12:21:00Z"),  # 12:00 + 12 prep + 9 travel
    ],
)
def test_trk13_trk16_new_order_eta_uses_default_distance(client, db_path, order, expected_eta):
    response = client.post("/orders", json=order)

    assert response.status_code == 201
    assert response.json()["estimated_arrival_at"] == expected_eta
    assert client.get("/orders/1").json()["estimated_arrival_at"] == expected_eta
    # No coordinates were sent, so none are stored.
    assert fetch(db_path, "SELECT order_id, delivery_lat, delivery_lng FROM order_tracking") == [
        (1, None, None)
    ]


@pytest.mark.parametrize(
    "change",
    [{"restaurant_id": 999}, {"items": [{"menu_item_id": 4, "quantity": 1}]}],
    ids=["unknown-restaurant", "item-from-another-restaurant"],
)
def test_trk01_failed_order_writes_no_history(client, count_rows, change):
    response = client.post("/orders", json={**ORDER_R1, **change})

    assert response.status_code == 422
    assert count_rows("orders") == 0
    assert count_rows("order_tracking") == 0
    assert count_rows("order_status_history") == 0


def test_trk01_trk18_created_at_and_history_use_one_clock_read(db_path):
    # A clock that moves one minute every time it is read.
    reads = iter(datetime(2026, 10, 30, 12, 0, tzinfo=UTC) + timedelta(minutes=n) for n in range(9))
    app = create_app(db_path=db_path, clock=lambda: next(reads))
    with TestClient(app) as ticking_client:
        body = ticking_client.post("/orders", json=ORDER_R1).json()

    assert body["created_at"] == "2026-10-30T12:00:00Z"
    assert body["estimated_arrival_at"] == "2026-10-30T12:29:00Z"
    assert fetch(db_path, "SELECT changed_at FROM order_status_history") == [
        ("2026-10-30T12:00:00+00:00",)
    ]

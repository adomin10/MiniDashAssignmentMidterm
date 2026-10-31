"""GET /orders/{id}/tracking: status, ETA, history and the polling hint (Slice 8)."""

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from src.app import create_app

ORDER = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}], "address": "1 A St"}


def at(hour: int, minute: int) -> datetime:
    return datetime(2026, 10, 30, hour, minute, tzinfo=UTC)


class MovableClock:
    """A clock that stays at one time until the test moves it."""

    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now


def place_and_move(client: TestClient, *statuses: str) -> None:
    """Place order 1, then apply each status in turn (each must be allowed)."""
    assert client.post("/orders", json=ORDER).status_code == 201
    for status in statuses:
        assert client.patch("/orders/1/status", json={"status": status}).status_code == 200


def test_trk09_tracking_returns_full_shape(db_path):
    clock = MovableClock(at(12, 0))
    with TestClient(create_app(db_path=db_path, clock=clock)) as client:
        client.post("/orders", json=ORDER)
        clock.now = at(12, 5)
        client.patch("/orders/1/status", json={"status": "PREPARING"})

        response = client.get("/orders/1/tracking")

    assert response.status_code == 200
    assert response.json() == {
        "order_id": 1,
        "status": "PREPARING",
        "estimated_arrival_at": "2026-10-30T12:34:00Z",  # 12:05 + 20 prep + 9 travel
        "history": [
            {"status": "PLACED", "changed_at": "2026-10-30T12:00:00Z"},
            {"status": "PREPARING", "changed_at": "2026-10-30T12:05:00Z"},
        ],
        "poll_after_seconds": 5,
    }


def test_trk10_history_oldest_first_and_same_timestamp_in_insert_order(client):
    # The fixed test clock never moves, so all four entries share one timestamp.
    place_and_move(client, "PREPARING", "READY", "PICKED_UP")

    history = client.get("/orders/1/tracking").json()["history"]

    assert history == [
        {"status": "PLACED", "changed_at": "2026-10-30T12:00:00Z"},
        {"status": "PREPARING", "changed_at": "2026-10-30T12:00:00Z"},
        {"status": "READY", "changed_at": "2026-10-30T12:00:00Z"},
        {"status": "PICKED_UP", "changed_at": "2026-10-30T12:00:00Z"},
    ]


def test_trk10_history_lists_only_that_order(client):
    place_and_move(client, "PREPARING")  # order 1
    client.post("/orders", json=ORDER)  # order 2, still PLACED

    history = client.get("/orders/2/tracking").json()["history"]

    assert history == [{"status": "PLACED", "changed_at": "2026-10-30T12:00:00Z"}]


@pytest.mark.parametrize(
    "moves",
    [(), ("PREPARING",), ("PREPARING", "READY"), ("PREPARING", "READY", "PICKED_UP")],
    ids=["PLACED", "PREPARING", "READY", "PICKED_UP"],
)
def test_trk11_active_order_polls_every_5_seconds(client, moves):
    place_and_move(client, *moves)

    body = client.get("/orders/1/tracking").json()

    assert body["poll_after_seconds"] == 5
    assert body["estimated_arrival_at"] is not None


@pytest.mark.parametrize(
    "moves",
    [("PREPARING", "READY", "PICKED_UP", "DELIVERED"), ("CANCELLED",)],
    ids=["DELIVERED", "CANCELLED"],
)
def test_trk12_terminal_order_stops_polling(client, moves):
    place_and_move(client, *moves)

    body = client.get("/orders/1/tracking").json()

    assert body["status"] == moves[-1]
    assert body["poll_after_seconds"] is None
    assert body["estimated_arrival_at"] is None
    assert body["history"][-1]["status"] == moves[-1]


def test_trk06_tracking_unknown_order_is_404(client):
    response = client.get("/orders/999/tracking")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"


def test_tracking_with_out_of_range_id_is_422_not_500(client):
    response = client.get(f"/orders/{2**63}/tracking")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

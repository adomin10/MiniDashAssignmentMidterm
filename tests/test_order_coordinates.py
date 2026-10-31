"""Optional delivery coordinates on POST /orders (Slice 5)."""

import json
import sqlite3

import pytest

# Restaurant 1 (prep 20) is at 40.7158, -73.9970 (src/seed.py).
ORDER = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}], "address": "1 A St"}


def fetch(db_path: str, sql: str) -> list[tuple]:
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(sql).fetchall()
    finally:
        conn.close()


def assert_nothing_stored(count_rows) -> None:
    assert count_rows("orders") == 0
    assert count_rows("order_items") == 0
    assert count_rows("order_tracking") == 0
    assert count_rows("order_status_history") == 0


@pytest.mark.parametrize(
    "coordinates",
    [
        {"delivery_lat": 40.72},
        {"delivery_lng": -73.99},
        {"delivery_lat": 40.72, "delivery_lng": None},
    ],
    ids=["only-lat", "only-lng", "lng-null"],
)
def test_trk20_half_pair_is_rejected_and_stores_nothing(client, count_rows, coordinates):
    response = client.post("/orders", json={**ORDER, **coordinates})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_COORDINATES"
    assert_nothing_stored(count_rows)


@pytest.mark.parametrize(
    ("lat", "lng"),
    [(90, 180), (-90, -180), (90, -180), (-90, 180)],
)
def test_trk20_range_limits_are_inclusive(client, lat, lng):
    response = client.post("/orders", json={**ORDER, "delivery_lat": lat, "delivery_lng": lng})

    assert response.status_code == 201


@pytest.mark.parametrize(
    ("lat", "lng"),
    [
        ("90.000001", "0"),
        ("-90.000001", "0"),
        ("0", "180.000001"),
        ("0", "-180.000001"),
        ("NaN", "0"),  # Python's JSON parser accepts NaN and Infinity (tasks.md A1)
        ("0", "Infinity"),
    ],
)
def test_trk20_out_of_range_is_rejected_and_stores_nothing(client, count_rows, lat, lng):
    # Raw JSON text, so NaN and Infinity reach the API exactly as written.
    body = json.dumps(ORDER)[:-1] + f', "delivery_lat": {lat}, "delivery_lng": {lng}}}'

    response = client.post("/orders", content=body, headers={"Content-Type": "application/json"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "INVALID_COORDINATES"
    assert_nothing_stored(count_rows)


@pytest.mark.parametrize(
    ("lat", "lng", "expected_eta"),
    [
        # At the restaurant itself: 0 km, 0 travel -> 12:00 + 20 prep
        (40.7158, -73.9970, "2026-10-30T12:20:00Z"),
        # 0.01 degrees due north, along the meridian: 6371 * pi/180 * 0.01 = 1.112 -> 1.11 km;
        # 1.11 * 3 = 3.33 -> 4 minutes -> 12:00 + 20 + 4
        (40.7258, -73.9970, "2026-10-30T12:24:00Z"),
    ],
)
def test_trk15_coordinates_change_the_eta(client, db_path, lat, lng, expected_eta):
    response = client.post("/orders", json={**ORDER, "delivery_lat": lat, "delivery_lng": lng})

    assert response.status_code == 201
    assert response.json()["estimated_arrival_at"] == expected_eta
    assert client.get("/orders/1").json()["estimated_arrival_at"] == expected_eta
    assert fetch(db_path, "SELECT order_id, delivery_lat, delivery_lng FROM order_tracking") == [
        (1, lat, lng)
    ]

"""Track C tables and seed locations, checked directly in SQLite (Slice 3)."""

import sqlite3

import pytest

from src.db import connect, init_db


@pytest.fixture
def conn(db_path):
    init_db(db_path)
    connection = connect(db_path)
    yield connection
    connection.close()


def add_order(conn: sqlite3.Connection) -> int:
    cursor = conn.execute(
        "INSERT INTO orders (restaurant_id, status, total_cents, address, created_at)"
        " VALUES (1, 'PLACED', 1450, '1 Test St', '2026-10-30T12:00:00+00:00')"
    )
    return cursor.lastrowid


def add_history(conn: sqlite3.Connection, order_id: int, status: str) -> None:
    conn.execute(
        "INSERT INTO order_status_history (order_id, status, changed_at) VALUES (?, ?, ?)",
        (order_id, status, "2026-10-30T12:00:00+00:00"),
    )


@pytest.mark.parametrize("status", ["SHIPPED", "placed", ""])
def test_history_rejects_unknown_status(conn, status):
    order_id = add_order(conn)
    add_history(conn, order_id, "PLACED")  # a known status on the same order is accepted

    with pytest.raises(sqlite3.IntegrityError, match="CHECK constraint failed"):
        add_history(conn, order_id, status)


def test_every_seeded_restaurant_has_a_location_in_range(conn):
    rows = conn.execute(
        "SELECT r.id, l.lat, l.lng FROM restaurants r"
        " LEFT JOIN restaurant_locations l ON l.restaurant_id = r.id ORDER BY r.id"
    ).fetchall()

    assert [row["id"] for row in rows] == [1, 2, 3, 4, 5]
    for row in rows:
        # Manhattan, roughly; also catches a missing row (NULL) or swapped lat / lng
        assert row["lat"] is not None and 40.70 <= row["lat"] <= 40.88, row["id"]
        assert row["lng"] is not None and -74.02 <= row["lng"] <= -73.91, row["id"]


def test_init_db_runs_twice_without_error(db_path, count_rows):
    init_db(db_path)
    init_db(db_path)

    assert count_rows("restaurants") == 5
    assert count_rows("restaurant_locations") == 5
    assert count_rows("order_tracking") == 0
    assert count_rows("order_status_history") == 0

"""SQL for order tracking: restaurant data for the ETA, tracking rows, status history.

Callers own the transaction.
"""

import sqlite3


def get_restaurant_for_eta(conn: sqlite3.Connection, restaurant_id: int) -> dict | None:
    """The restaurant's avg_prep_minutes and location (lat, lng)."""
    row = conn.execute(
        "SELECT r.avg_prep_minutes, l.lat, l.lng FROM restaurants r"
        " JOIN restaurant_locations l ON l.restaurant_id = r.id WHERE r.id = ?",
        (restaurant_id,),
    ).fetchone()
    return dict(row) if row else None


def insert_tracking(
    conn: sqlite3.Connection,
    order_id: int,
    delivery_lat: float | None,
    delivery_lng: float | None,
    eta: str,
) -> None:
    conn.execute(
        "INSERT INTO order_tracking (order_id, delivery_lat, delivery_lng, estimated_arrival_at)"
        " VALUES (?, ?, ?, ?)",
        (order_id, delivery_lat, delivery_lng, eta),
    )


def get_order_for_tracking(conn: sqlite3.Connection, order_id: int) -> dict | None:
    row = conn.execute("SELECT status FROM orders WHERE id = ?", (order_id,)).fetchone()
    return dict(row) if row else None


def update_status_if(conn: sqlite3.Connection, order_id: int, expected: str, new: str) -> bool:
    """Set the status only if it is still `expected`. False if someone else changed it first."""
    cursor = conn.execute(
        "UPDATE orders SET status = ? WHERE id = ? AND status = ?", (new, order_id, expected)
    )
    return cursor.rowcount == 1


def add_history(conn: sqlite3.Connection, order_id: int, status: str, changed_at: str) -> None:
    conn.execute(
        "INSERT INTO order_status_history (order_id, status, changed_at) VALUES (?, ?, ?)",
        (order_id, status, changed_at),
    )

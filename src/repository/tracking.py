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
    """The order's status and stored ETA, plus everything a new ETA needs, in one query."""
    row = conn.execute(
        "SELECT o.status, t.estimated_arrival_at, r.avg_prep_minutes,"
        " l.lat AS rest_lat, l.lng AS rest_lng, t.delivery_lat, t.delivery_lng"
        " FROM orders o"
        " JOIN restaurants r ON r.id = o.restaurant_id"
        " LEFT JOIN restaurant_locations l ON l.restaurant_id = o.restaurant_id"
        " LEFT JOIN order_tracking t ON t.order_id = o.id"
        " WHERE o.id = ?",
        (order_id,),
    ).fetchone()
    return dict(row) if row else None


def update_status_if(
    conn: sqlite3.Connection, order_id: int, expected: str, new: str, eta: str | None
) -> bool:
    """Set the status and ETA only if the status is still `expected`.

    False (and nothing changed) if someone else changed the status first.
    """
    cursor = conn.execute(
        "UPDATE orders SET status = ? WHERE id = ? AND status = ?", (new, order_id, expected)
    )
    if cursor.rowcount != 1:
        return False
    conn.execute(
        "UPDATE order_tracking SET estimated_arrival_at = ? WHERE order_id = ?", (eta, order_id)
    )
    return True


def add_history(conn: sqlite3.Connection, order_id: int, status: str, changed_at: str) -> None:
    conn.execute(
        "INSERT INTO order_status_history (order_id, status, changed_at) VALUES (?, ?, ?)",
        (order_id, status, changed_at),
    )


def list_history(conn: sqlite3.Connection, order_id: int) -> list[dict]:
    """Oldest first; entries with the same time in the order they were recorded (TRK-10)."""
    rows = conn.execute(
        "SELECT status, changed_at FROM order_status_history WHERE order_id = ?"
        " ORDER BY changed_at, id",
        (order_id,),
    ).fetchall()
    return [dict(row) for row in rows]

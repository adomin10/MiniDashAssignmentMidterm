"""SQL for orders and their line items. Callers own the transaction."""

import sqlite3


def insert_order(
    conn: sqlite3.Connection,
    restaurant_id: int,
    status: str,
    total_cents: int,
    address: str,
    created_at: str,
    lines: list[tuple[int, int, int]],
) -> int:
    """Insert an order and its lines, given as (menu_item_id, quantity, unit_price_cents). Returns the order id."""
    cursor = conn.execute(
        "INSERT INTO orders (restaurant_id, status, total_cents, address, created_at)"
        " VALUES (?, ?, ?, ?, ?)",
        (restaurant_id, status, total_cents, address, created_at),
    )
    order_id = cursor.lastrowid
    conn.executemany(
        "INSERT INTO order_items (order_id, menu_item_id, quantity, unit_price_cents)"
        " VALUES (?, ?, ?, ?)",
        [(order_id, *line) for line in lines],
    )
    return order_id


def get_order(conn: sqlite3.Connection, order_id: int) -> dict | None:
    row = conn.execute(
        "SELECT o.id, o.restaurant_id, o.status, o.total_cents, o.address, o.created_at,"
        " t.estimated_arrival_at"
        " FROM orders o LEFT JOIN order_tracking t ON t.order_id = o.id WHERE o.id = ?",
        (order_id,),
    ).fetchone()
    return dict(row) if row else None


def get_order_items(conn: sqlite3.Connection, order_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT oi.menu_item_id, mi.name, oi.quantity, oi.unit_price_cents"
        " FROM order_items oi JOIN menu_items mi ON mi.id = oi.menu_item_id"
        " WHERE oi.order_id = ? ORDER BY oi.id",
        (order_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def update_status(conn: sqlite3.Connection, order_id: int, status: str) -> bool:
    """Set the order's status. Returns False if the order does not exist."""
    cursor = conn.execute("UPDATE orders SET status = ? WHERE id = ?", (status, order_id))
    return cursor.rowcount == 1

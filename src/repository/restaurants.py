"""SQL for restaurants and their menus."""

import sqlite3
from collections.abc import Iterable


def list_restaurants(conn: sqlite3.Connection) -> list[dict]:
    rows = conn.execute(
        "SELECT id, name, cuisine, opens_at, closes_at, avg_prep_minutes"
        " FROM restaurants ORDER BY id"
    ).fetchall()
    return [dict(row) for row in rows]


def get_restaurant(conn: sqlite3.Connection, restaurant_id: int) -> dict | None:
    row = conn.execute(
        "SELECT id, name, cuisine, opens_at, closes_at, avg_prep_minutes"
        " FROM restaurants WHERE id = ?",
        (restaurant_id,),
    ).fetchone()
    return dict(row) if row else None


def list_menu_items(conn: sqlite3.Connection, restaurant_id: int) -> list[dict]:
    rows = conn.execute(
        "SELECT id, name, price_cents FROM menu_items WHERE restaurant_id = ? ORDER BY id",
        (restaurant_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_menu_items(
    conn: sqlite3.Connection, restaurant_id: int, item_ids: Iterable[int]
) -> dict[int, dict]:
    """Return the restaurant's menu items among item_ids, keyed by id. Ids not on its menu are absent."""
    ids = list(item_ids)
    placeholders = ", ".join("?" for _ in ids)
    rows = conn.execute(
        f"SELECT id, name, price_cents FROM menu_items"
        f" WHERE restaurant_id = ? AND id IN ({placeholders})",
        (restaurant_id, *ids),
    ).fetchall()
    return {row["id"]: dict(row) for row in rows}

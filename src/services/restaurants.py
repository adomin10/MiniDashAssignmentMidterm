"""Restaurant and menu rules."""

import sqlite3

from src.errors import NotFoundError
from src.repository import restaurants as restaurants_repo


def list_restaurants(conn: sqlite3.Connection) -> list[dict]:
    return restaurants_repo.list_restaurants(conn)


def get_menu(conn: sqlite3.Connection, restaurant_id: int) -> list[dict]:
    if restaurants_repo.get_restaurant(conn, restaurant_id) is None:
        raise NotFoundError("RESTAURANT_NOT_FOUND", f"Restaurant {restaurant_id} does not exist.")
    return restaurants_repo.list_menu_items(conn, restaurant_id)

"""Order rules: placing an order, reading it back, and changing its status."""

import sqlite3

from src.clock import Clock
from src.errors import InvalidRequestError, NotFoundError
from src.models import OrderCreate, OrderStatus
from src.repository import orders as orders_repo
from src.repository import restaurants as restaurants_repo
from src.services import tracking as tracking_service


def check_coordinates(lat: float | None, lng: float | None) -> None:
    """Both or neither, and in range (TRK-20)."""
    if (lat is None) != (lng is None):
        raise InvalidRequestError(
            "INVALID_COORDINATES", "Send both delivery_lat and delivery_lng, or neither."
        )
    # "Not inside the range" rather than "below or above it", so NaN (false in every
    # comparison) is rejected too.
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lng <= 180):
        raise InvalidRequestError(
            "INVALID_COORDINATES",
            "delivery_lat must be between -90 and 90, and delivery_lng between -180 and 180.",
        )


def place_order(conn: sqlite3.Connection, clock: Clock, request: OrderCreate) -> dict:
    check_coordinates(request.delivery_lat, request.delivery_lng)
    if restaurants_repo.get_restaurant(conn, request.restaurant_id) is None:
        raise InvalidRequestError(
            "UNKNOWN_RESTAURANT", f"Restaurant {request.restaurant_id} does not exist."
        )

    item_ids = {item.menu_item_id for item in request.items}
    menu = restaurants_repo.get_menu_items(conn, request.restaurant_id, item_ids)
    missing = sorted(item_ids - menu.keys())
    if missing:
        raise InvalidRequestError(
            "INVALID_MENU_ITEM",
            f"Menu items {missing} are not on restaurant {request.restaurant_id}'s menu.",
        )

    # Price each line from the menu now; the stored unit price doesn't change if the menu does.
    lines = [
        (item.menu_item_id, item.quantity, menu[item.menu_item_id]["price_cents"])
        for item in request.items
    ]
    total_cents = sum(quantity * unit_price for _, quantity, unit_price in lines)

    placed_at = clock()  # read once: created_at and the PLACED history entry must match (TRK-01)
    with conn:  # order, lines, tracking row and PLACED history commit together or not at all
        order_id = orders_repo.insert_order(
            conn,
            request.restaurant_id,
            OrderStatus.PLACED.value,
            total_cents,
            request.address,
            placed_at.isoformat(),
            lines,
        )
        tracking_service.start_tracking(
            conn,
            order_id,
            request.restaurant_id,
            placed_at,
            request.delivery_lat,
            request.delivery_lng,
        )
    return get_order(conn, order_id)


def get_order(conn: sqlite3.Connection, order_id: int) -> dict:
    order = orders_repo.get_order(conn, order_id)
    if order is None:
        raise NotFoundError("ORDER_NOT_FOUND", f"Order {order_id} does not exist.")
    order["items"] = [
        {**item, "line_total_cents": item["quantity"] * item["unit_price_cents"]}
        for item in orders_repo.get_order_items(conn, order_id)
    ]
    return order


def update_status(conn: sqlite3.Connection, order_id: int, status: OrderStatus) -> dict:
    with conn:
        updated = orders_repo.update_status(conn, order_id, status.value)
    if not updated:
        raise NotFoundError("ORDER_NOT_FOUND", f"Order {order_id} does not exist.")
    return get_order(conn, order_id)

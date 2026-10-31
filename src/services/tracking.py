"""Order tracking rules: the status history and the stored ETA."""

import sqlite3
from datetime import datetime

from src.models import OrderStatus
from src.repository import tracking as tracking_repo
from src.tracking.eta import compute_eta, distance_km


def start_tracking(
    conn: sqlite3.Connection,
    order_id: int,
    restaurant_id: int,
    placed_at: datetime,
    delivery_lat: float | None,
    delivery_lng: float | None,
) -> None:
    """Write the order's tracking row (coordinates + first ETA) and its PLACED history entry.

    Called by place_order inside its transaction, with the same clock value as created_at.
    """
    restaurant = tracking_repo.get_restaurant_for_eta(conn, restaurant_id)
    distance = distance_km(restaurant["lat"], restaurant["lng"], delivery_lat, delivery_lng)
    eta = compute_eta(OrderStatus.PLACED, placed_at, restaurant["avg_prep_minutes"], distance)
    tracking_repo.insert_tracking(conn, order_id, delivery_lat, delivery_lng, eta.isoformat())
    tracking_repo.add_history(conn, order_id, OrderStatus.PLACED.value, placed_at.isoformat())

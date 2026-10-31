"""Order tracking rules: the status history, the stored ETA, and the tracking view."""

import sqlite3
from datetime import datetime

from src.clock import Clock
from src.errors import ConflictError, NotFoundError
from src.models import OrderStatus
from src.repository import tracking as tracking_repo
from src.tracking.eta import compute_eta, distance_km
from src.tracking.status_flow import TERMINAL, parse_status, validate_transition

# How long a client should wait before asking again, while the order is still moving (TRK-11).
POLL_AFTER_SECONDS = 5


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


def change_status(conn: sqlite3.Connection, clock: Clock, order_id: int, raw_status: str) -> None:
    """Move the order to raw_status if the status flow allows it, recompute its ETA (TRK-13),
    and record the change in the history.

    Checks in this order: UNKNOWN_STATUS (422), ORDER_NOT_FOUND (404), then CANCEL_NOT_ALLOWED /
    INVALID_TRANSITION (409). A rejected change writes nothing.
    """
    target = parse_status(raw_status)
    order = tracking_repo.get_order_for_tracking(conn, order_id)
    if order is None:
        raise NotFoundError("ORDER_NOT_FOUND", f"Order {order_id} does not exist.")
    current = OrderStatus(order["status"])
    validate_transition(order_id, current, target)

    changed_at = clock()
    distance = distance_km(
        order["rest_lat"], order["rest_lng"], order["delivery_lat"], order["delivery_lng"]
    )
    eta = compute_eta(target, changed_at, order["avg_prep_minutes"], distance)  # None if final
    eta_text = None if eta is None else eta.isoformat()

    with conn:  # status, ETA and history commit together or not at all (TRK-08)
        # Only updates if the status is still the one read above; else someone moved it first.
        if not tracking_repo.update_status_if(
            conn, order_id, current.value, target.value, eta_text
        ):
            raise ConflictError(
                "INVALID_TRANSITION",
                f"Cannot move order {order_id} from {current} to {target}: "
                "its status was changed by another update first.",
            )
        tracking_repo.add_history(conn, order_id, target.value, changed_at.isoformat())


def get_tracking(conn: sqlite3.Connection, order_id: int) -> dict:
    """Current status, ETA, full history and the polling hint (TRK-09 to TRK-12)."""
    order = tracking_repo.get_order_for_tracking(conn, order_id)
    if order is None:
        raise NotFoundError("ORDER_NOT_FOUND", f"Order {order_id} does not exist.")
    status = OrderStatus(order["status"])
    return {
        "order_id": order_id,
        "status": status,
        "estimated_arrival_at": order["estimated_arrival_at"],
        "history": tracking_repo.list_history(conn, order_id),
        "poll_after_seconds": None if status in TERMINAL else POLL_AFTER_SECONDS,  # null: stop
    }

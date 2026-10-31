"""HTTP routes for orders."""

from fastapi import APIRouter

from src.models import Order, OrderCreate, StatusUpdate
from src.routes.deps import AppClock, Conn, IdPath
from src.services import orders as orders_service
from src.services import tracking as tracking_service

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=Order, status_code=201)
def place_order(body: OrderCreate, conn: Conn, clock: AppClock) -> dict:
    return orders_service.place_order(conn, clock, body)


@router.get("/{order_id}", response_model=Order)
def get_order(order_id: IdPath, conn: Conn) -> dict:
    return orders_service.get_order(conn, order_id)


@router.patch("/{order_id}/status", response_model=Order)
def update_status(order_id: IdPath, body: StatusUpdate, conn: Conn, clock: AppClock) -> dict:
    tracking_service.change_status(conn, clock, order_id, body.status)
    return orders_service.get_order(conn, order_id)

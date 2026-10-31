"""HTTP route for order tracking: GET /orders/{id}/tracking."""

from fastapi import APIRouter

from src.models import Tracking
from src.routes.deps import Conn, IdPath
from src.services import tracking as tracking_service

router = APIRouter(prefix="/orders", tags=["tracking"])


@router.get("/{order_id}/tracking", response_model=Tracking)
def get_tracking(order_id: IdPath, conn: Conn) -> dict:
    return tracking_service.get_tracking(conn, order_id)

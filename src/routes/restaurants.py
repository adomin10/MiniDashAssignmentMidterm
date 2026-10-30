"""HTTP routes for restaurants and menus."""

from fastapi import APIRouter

from src.models import MenuItem, Restaurant
from src.routes.deps import Conn, IdPath
from src.services import restaurants as restaurants_service

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


@router.get("", response_model=list[Restaurant])
def list_restaurants(conn: Conn) -> list[dict]:
    return restaurants_service.list_restaurants(conn)


@router.get("/{restaurant_id}/menu", response_model=list[MenuItem])
def get_menu(restaurant_id: IdPath, conn: Conn) -> list[dict]:
    return restaurants_service.get_menu(conn, restaurant_id)

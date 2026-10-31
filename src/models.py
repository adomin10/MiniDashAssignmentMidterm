"""Request and response shapes for the HTTP API."""

from datetime import datetime
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

# Largest value SQLite can store in an INTEGER column; bigger ids would crash the query.
MAX_ID = 2**63 - 1

Id = Annotated[int, Field(ge=1, le=MAX_ID)]


class OrderStatus(StrEnum):
    PLACED = "PLACED"
    PREPARING = "PREPARING"
    READY = "READY"
    PICKED_UP = "PICKED_UP"
    DELIVERED = "DELIVERED"
    CANCELLED = "CANCELLED"


class Restaurant(BaseModel):
    id: int
    name: str
    cuisine: str
    opens_at: str
    closes_at: str
    avg_prep_minutes: int


class MenuItem(BaseModel):
    id: int
    name: str
    price_cents: int


class OrderItemIn(BaseModel):
    menu_item_id: Id
    quantity: int = Field(ge=1, le=100)


class OrderCreate(BaseModel):
    restaurant_id: Id
    items: list[OrderItemIn] = Field(min_length=1, max_length=50)
    address: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    # Optional; both or neither, checked in the service (TRK-20). Without them, 3.0 km (TRK-16).
    delivery_lat: float | None = None
    delivery_lng: float | None = None


class OrderItemOut(BaseModel):
    menu_item_id: int
    name: str
    quantity: int
    unit_price_cents: int
    line_total_cents: int


class Order(BaseModel):
    id: int
    restaurant_id: int
    status: OrderStatus
    address: str
    created_at: datetime
    estimated_arrival_at: datetime | None  # null once DELIVERED or CANCELLED (TRK-17)
    items: list[OrderItemOut]
    total_cents: int


class HistoryEntry(BaseModel):
    status: OrderStatus
    changed_at: datetime


class Tracking(BaseModel):
    order_id: int
    status: OrderStatus
    estimated_arrival_at: datetime | None  # null once DELIVERED or CANCELLED (TRK-17)
    history: list[HistoryEntry]  # oldest first (TRK-10)
    poll_after_seconds: int | None  # null once DELIVERED or CANCELLED: stop polling (TRK-12)


class StatusUpdate(BaseModel):
    # A plain str, not OrderStatus: the service rejects unknown values with our own
    # UNKNOWN_STATUS code (TRK-05) instead of FastAPI's generic VALIDATION_ERROR.
    status: str

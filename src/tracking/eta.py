"""ETA math (TRK-13 to TRK-17). Pure: no database, no clock, no HTTP."""

import math
from datetime import datetime, timedelta

from src.models import OrderStatus

EARTH_RADIUS_KM = 6371.0
DEFAULT_DISTANCE_KM = 3.0  # used when the order has no delivery coordinates (TRK-16)
MINUTES_PER_KM = 3  # 20 km/h
PICKUP_WAIT_MINUTES = 5


def distance_km(
    rest_lat: float, rest_lng: float, dest_lat: float | None, dest_lng: float | None
) -> float:
    """Haversine (great-circle) distance in km, rounded to 2 decimals. Default if no destination."""
    if dest_lat is None or dest_lng is None:
        return DEFAULT_DISTANCE_KM
    lat1, lng1, lat2, lng2 = map(math.radians, (rest_lat, rest_lng, dest_lat, dest_lng))
    a = (
        math.sin((lat2 - lat1) / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin((lng2 - lng1) / 2) ** 2
    )
    return round(2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a)), 2)


def travel_minutes(distance: float) -> int:
    """Whole minutes to drive distance km, rounded up (TRK-14)."""
    # Round first so floating point noise (3.0000000000000004 km) can't add a minute.
    return math.ceil(round(distance, 2) * MINUTES_PER_KM)


def compute_eta(
    status: OrderStatus, changed_at: datetime, prep_minutes: int, distance: float
) -> datetime | None:
    """changed_at plus the minutes left for status (design.md, ETA Model). None once terminal."""
    travel = travel_minutes(distance)
    if status in (OrderStatus.PLACED, OrderStatus.PREPARING):
        remaining = prep_minutes + travel
    elif status == OrderStatus.READY:
        remaining = PICKUP_WAIT_MINUTES + travel
    elif status == OrderStatus.PICKED_UP:
        remaining = travel
    else:  # DELIVERED, CANCELLED
        return None
    return changed_at + timedelta(minutes=remaining)

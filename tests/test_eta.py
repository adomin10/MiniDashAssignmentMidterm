"""ETA math on its own, with no database or HTTP (Slice 2)."""

from datetime import UTC, datetime

import pytest

from src.models import OrderStatus
from src.tracking.eta import compute_eta, distance_km, travel_minutes


def at(hour: int, minute: int) -> datetime:
    return datetime(2026, 10, 30, hour, minute, tzinfo=UTC)


@pytest.mark.parametrize(
    ("distance", "expected"),
    [
        (0, 0),
        (3.00, 9),
        (3.01, 10),  # 9.03 rounds up
        (4.00, 12),
        (3.0000000000000004, 9),  # float noise just above 3.0; without rounding this is 10
    ],
)
def test_trk14_travel_minutes_boundaries(distance, expected):
    assert travel_minutes(distance) == expected


@pytest.mark.parametrize(
    ("points", "expected"),
    [
        ((0, 0, 0, 0), 0.0),
        # 1 degree of a great circle: 6371 * pi / 180 = 111.1949...
        ((0, 0, 1, 0), 111.19),
        # 1 degree of longitude at 60 N; spherical law of cosines gives 55.5969...
        ((60, 0, 60, 1), 55.6),
        # Opposite side of the Earth: pi * 6371 = 20015.0868...
        ((0, 0, 0, 180), 20015.09),
    ],
)
def test_trk15_haversine_known_values(points, expected):
    assert distance_km(*points) == expected


def test_trk16_missing_coordinates_use_default_distance():
    distance = distance_km(40.7711, -73.9837, None, None)

    assert distance == 3.0
    assert travel_minutes(distance) == 9


# design.md worked example: prep 20 minutes, 4.00 km, so travel is 12 minutes.
@pytest.mark.parametrize(
    ("status", "changed_at", "expected"),
    [
        (OrderStatus.PLACED, at(12, 0), at(12, 32)),  # 20 prep + 12 travel
        (OrderStatus.PREPARING, at(12, 5), at(12, 37)),  # 20 prep + 12 travel
        (OrderStatus.READY, at(12, 25), at(12, 42)),  # 5 pickup wait + 12 travel
        (OrderStatus.PICKED_UP, at(12, 31), at(12, 43)),  # 12 travel
    ],
)
def test_trk13_eta_per_status(status, changed_at, expected):
    assert compute_eta(status, changed_at, 20, 4.00) == expected


@pytest.mark.parametrize("status", [OrderStatus.DELIVERED, OrderStatus.CANCELLED])
def test_trk17_terminal_status_has_no_eta(status):
    assert compute_eta(status, at(12, 44), 20, 4.00) is None

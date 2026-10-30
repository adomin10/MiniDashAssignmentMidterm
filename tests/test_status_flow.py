"""Status flow rules on their own, with no database or HTTP (Slice 1)."""

import pytest

from src.errors import ConflictError, InvalidRequestError
from src.models import OrderStatus
from src.tracking.status_flow import next_status, parse_status, validate_transition

PLACED = OrderStatus.PLACED
PREPARING = OrderStatus.PREPARING
READY = OrderStatus.READY
PICKED_UP = OrderStatus.PICKED_UP
DELIVERED = OrderStatus.DELIVERED
CANCELLED = OrderStatus.CANCELLED

OK = None
BAD = "INVALID_TRANSITION"
NO_CANCEL = "CANCEL_NOT_ALLOWED"

# Expected result of every from -> to pair, written out by hand (6 x 6 = 36).
TARGETS = (PLACED, PREPARING, READY, PICKED_UP, DELIVERED, CANCELLED)
# fmt: off
EXPECTED = {
    #  from         PLACED  PREPARING  READY  PICKED_UP  DELIVERED  CANCELLED
    PLACED:        (BAD,    OK,        BAD,   BAD,       BAD,       OK),
    PREPARING:     (BAD,    BAD,       OK,    BAD,       BAD,       NO_CANCEL),
    READY:         (BAD,    BAD,       BAD,   OK,        BAD,       NO_CANCEL),
    PICKED_UP:     (BAD,    BAD,       BAD,   BAD,       OK,        NO_CANCEL),
    DELIVERED:     (BAD,    BAD,       BAD,   BAD,       BAD,       BAD),
    CANCELLED:     (BAD,    BAD,       BAD,   BAD,       BAD,       BAD),
}
# fmt: on
PAIRS = [
    (current, target, expected)
    for current, row in EXPECTED.items()
    for target, expected in zip(TARGETS, row, strict=True)
]


@pytest.mark.parametrize(("current", "target", "expected"), PAIRS)
def test_trk03_only_listed_transitions_are_allowed(current, target, expected):
    if expected is OK:
        assert validate_transition(7, current, target) is None
    else:
        with pytest.raises(ConflictError) as error:
            validate_transition(7, current, target)
        assert error.value.code == expected


def test_trk03_table_covers_all_36_pairs():
    assert len({(current, target) for current, target, _ in PAIRS}) == 36


@pytest.mark.parametrize("current", [PREPARING, READY, PICKED_UP])
def test_trk04_cancel_after_preparing_is_cancel_not_allowed(current):
    with pytest.raises(ConflictError) as error:
        validate_transition(7, current, CANCELLED)

    assert error.value.code == "CANCEL_NOT_ALLOWED"
    assert error.value.message == (
        "Order 7 can no longer be cancelled. "
        f"The restaurant has already started on it (current status: {current.value})."
    )


@pytest.mark.parametrize("current", [DELIVERED, CANCELLED])
def test_trk03_cancel_from_terminal_is_invalid_transition(current):
    with pytest.raises(ConflictError) as error:
        validate_transition(7, current, CANCELLED)

    assert error.value.code == "INVALID_TRANSITION"
    assert error.value.message == f"Cannot move order 7 from {current.value} to CANCELLED."


@pytest.mark.parametrize("value", ["SHIPPED", "placed", "", " PLACED"])
def test_trk05_unknown_status_is_rejected(value):
    with pytest.raises(InvalidRequestError) as error:
        parse_status(value)

    assert error.value.code == "UNKNOWN_STATUS"


@pytest.mark.parametrize(
    "value", ["PLACED", "PREPARING", "READY", "PICKED_UP", "DELIVERED", "CANCELLED"]
)
def test_trk05_exact_status_names_are_accepted(value):
    assert parse_status(value) == OrderStatus(value)


@pytest.mark.parametrize(
    ("current", "expected"),
    [
        (PLACED, PREPARING),
        (PREPARING, READY),
        (READY, PICKED_UP),
        (PICKED_UP, DELIVERED),
        (DELIVERED, None),
        (CANCELLED, None),
    ],
)
def test_next_status_steps_forward_and_stops_at_terminal(current, expected):
    assert next_status(current) == expected

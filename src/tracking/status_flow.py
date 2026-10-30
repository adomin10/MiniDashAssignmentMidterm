"""Order status flow rules (TRK-03, TRK-04, TRK-05). Pure: no database, no clock, no HTTP."""

from src.errors import ConflictError, InvalidRequestError
from src.models import OrderStatus

# The only allowed moves. Anything not listed (same status, skipping, backwards) is rejected.
ALLOWED_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]] = {
    OrderStatus.PLACED: frozenset({OrderStatus.PREPARING, OrderStatus.CANCELLED}),
    OrderStatus.PREPARING: frozenset({OrderStatus.READY}),
    OrderStatus.READY: frozenset({OrderStatus.PICKED_UP}),
    OrderStatus.PICKED_UP: frozenset({OrderStatus.DELIVERED}),
    OrderStatus.DELIVERED: frozenset(),
    OrderStatus.CANCELLED: frozenset(),
}

# Nothing is allowed out of these.
TERMINAL: frozenset[OrderStatus] = frozenset({OrderStatus.DELIVERED, OrderStatus.CANCELLED})


def parse_status(value: str) -> OrderStatus:
    """Return the status named exactly by value (case-sensitive, no trimming)."""
    try:
        return OrderStatus(value)
    except ValueError:
        raise InvalidRequestError(
            "UNKNOWN_STATUS",
            f"Unknown status {value!r}. Expected one of: {', '.join(OrderStatus)}.",
        ) from None


def validate_transition(order_id: int, current: OrderStatus, target: OrderStatus) -> None:
    """Return if current -> target is allowed, else raise ConflictError. order_id is for the message."""
    if target in ALLOWED_TRANSITIONS[current]:
        return
    # PLACED -> CANCELLED was allowed above, so a non-terminal order here has already started.
    if target == OrderStatus.CANCELLED and current not in TERMINAL:
        raise ConflictError(
            "CANCEL_NOT_ALLOWED",
            f"Order {order_id} can no longer be cancelled. "
            f"The restaurant has already started on it (current status: {current}).",
        )
    raise ConflictError(
        "INVALID_TRANSITION", f"Cannot move order {order_id} from {current} to {target}."
    )


def next_status(current: OrderStatus) -> OrderStatus | None:
    """The forward (non-cancel) step, or None for DELIVERED and CANCELLED. Used by the simulator."""
    if current in TERMINAL:
        return None
    (forward,) = ALLOWED_TRANSITIONS[current] - {OrderStatus.CANCELLED}
    return forward

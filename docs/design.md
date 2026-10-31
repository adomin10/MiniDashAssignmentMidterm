# MiniDash - Track C: Live Order Tracking

## design.md

## Overview

- This document covers how Live Order Tracking is to be built: which components are touched, the interfaces and data changes, how the ETA is computed, and the one design decision recorded as an ADR.
- The requirements this design satisfies are in [requirements.md](requirements.md). Criteria are referenced by ID (Ex: `TRK-03`).
- The feature is to fit inside the baseline's existing layers (routes -> services -> repository -> SQLite). No layer is to be skipped. Routes do not touch the database, and the repository does not make business decisions.
- The status rules and the ETA math are to be pure functions with no database and no clock calls inside them. They take everything they need as arguments. This keeps them small, easy to test with boundary values, and easy to hand to the AI as a single contract per slice.

> **Note:** File paths below are the real baseline paths under `src/`. Where the baseline already has a mechanism (the clock, the error format and error classes, plain service functions, the append-only schema file), the baseline's version is used (decisions D1–D6 in [tasks.md](tasks.md)).

## Components Touched

| Component | Status | Layer | Responsibility |
|---|---|---|---|
| `src/clock.py` | UNCHANGED (baseline) | core | `Clock = Callable[[], datetime]` and `utc_now()`. Injected through `create_app(clock=...)` → `app.state.clock` → `routes/deps.py` `AppClock`. The only place the real time is read. |
| `src/tracking/status_flow.py` | NEW | domain | The allowed transitions table, `parse_status()`, `validate_transition()`, `next_status()`. Uses the baseline `OrderStatus` from `src/models.py`. Pure. |
| `src/tracking/eta.py` | NEW | domain | `distance_km()`, `travel_minutes()`, `compute_eta()`. Pure. |
| `src/services/tracking.py` | NEW | service | Plain functions `start_tracking()`, `change_status()`, `get_tracking()`, in the same style as the baseline services. Ties the domain rules, the clock, and the repository together. |
| `src/repository/tracking.py` | NEW | repository | Tracking and status history reads / writes and the conditional status update. Raw SQL only, no rules. |
| `src/routes/tracking.py` | NEW | route | `GET /orders/{id}/tracking`. |
| `src/routes/orders.py` | MODIFIED | route | `PATCH /orders/{id}/status` now goes through `services/tracking.change_status()`. `POST /orders` accepts optional coordinates. |
| `src/routes/error_handlers.py` | MODIFIED | route | Maps the new `ConflictError` to 409, next to the baseline 404 / 422 handlers. |
| `src/errors.py` | MODIFIED | core | Adds `ConflictError(AppError)`. |
| `src/services/orders.py` | MODIFIED | service | `place_order()` validates coordinates and calls `start_tracking()` inside the same transaction. The baseline `update_status()` is removed (replaced by `change_status()`). |
| `src/repository/orders.py` | MODIFIED | repository | `get_order()` also reads `estimated_arrival_at` from `order_tracking`. The baseline `update_status()` is removed. |
| `src/models.py` | MODIFIED | route | New request / response models. `estimated_arrival_at` added to the order response. `StatusUpdate.status` becomes `str`. |
| `src/schema.sql`, `src/seed.py` | MODIFIED | data | New tables appended at the end of the schema (see [Data Changes](#data-changes)). `seed()` also inserts the restaurant locations. |
| `src/app.py` | MODIFIED | core | Includes the tracking router. |
| `scripts/simulate_driver.py` | NEW | tool | Driver simulator. Talks to the API over HTTP only, never to the database. |

**Not touched:** `GET /restaurants`, `GET /restaurants/{id}/menu`, menu items, order items, and order pricing.

## Component Diagram

```mermaid
flowchart LR
    Customer(["Customer client (src/static/index.html or any HTTP client)"])
    Sim([simulate_driver.py])

    subgraph Routes
        OR[routes/orders.py<br/>POST /orders<br/>PATCH /orders/id/status<br/>GET /orders/id]
        TR[routes/tracking.py<br/>GET /orders/id/tracking]
    end

    subgraph Services
        OS[services/orders.py]
        TS[services/tracking.py]
    end

    subgraph Domain["Domain (pure)"]
        SF[tracking/status_flow.py]
        ETA[tracking/eta.py]
    end

    CLK[clock.py<br/>Clock, injected<br/>via routes/deps.py]

    subgraph Repository
        ORP[repository/orders.py<br/>baseline]
        TRP[repository/tracking.py]
    end

    DB[(SQLite<br/>orders, restaurants<br/>restaurant_locations<br/>order_tracking<br/>order_status_history)]

    Customer -->|place order| OR
    Customer -->|poll every 5s| TR
    Sim -->|PATCH status<br/>over HTTP| OR
    Sim -->|GET tracking<br/>over HTTP| TR
    Sim -.->|imports next_status| SF

    OR --> OS
    OR --> TS
    TR --> TS
    OS --> TS
    OS --> ORP

    TS --> SF
    TS --> ETA
    OR -.->|passes| CLK
    TS --> TRP

    ORP --> DB
    TRP --> DB
```

## Interfaces

### HTTP

#### `PATCH /orders/{id}/status` (MODIFIED - behavior)

- Request body is unchanged from the baseline: `{ "status": "PREPARING" }`.
- `status` is declared as a plain `str` in the request model, NOT as the enum. If it were the enum, FastAPI would reject unknown values with its own generic 422 body, and TRK-05 requires our own `UNKNOWN_STATUS` code. The service converts and checks it.
- **200:** The updated order, same shape as `GET /orders/{id}`, now including `estimated_arrival_at`.
- **Errors:** `404 ORDER_NOT_FOUND`, `409 INVALID_TRANSITION`, `409 CANCEL_NOT_ALLOWED`, `422 UNKNOWN_STATUS`.
- **Criteria:** TRK-02 through TRK-08, TRK-13, TRK-17.

#### `GET /orders/{id}/tracking` (NEW)

```json
{
  "order_id": 7,
  "status": "PREPARING",
  "estimated_arrival_at": "INSERT DATE HERE",
  "history": [
    { "status": "PLACED",    "changed_at": "INSERT DATE HERE" },
    { "status": "PREPARING", "changed_at": "INSERT DATE HERE" }
  ],
  "poll_after_seconds": 5
}
```

- `estimated_arrival_at` is `null` once the order is `DELIVERED` or `CANCELLED`.
- `poll_after_seconds` is `5` while the order is active and `null` once it is terminal.
- **Errors:** `404 ORDER_NOT_FOUND`.
- **Criteria:** TRK-06, TRK-09 through TRK-12.

#### `POST /orders` (MODIFIED - additive)

- Two new OPTIONAL fields: `delivery_lat` (float) and `delivery_lng` (float). Both or neither.
- Everything else about the request and response is unchanged, except the response now includes `estimated_arrival_at`.
- **Errors:** `422 INVALID_COORDINATES` if only one is sent or either is out of range. No order row is written.
- **Criteria:** TRK-01, TRK-13, TRK-16, TRK-20.

#### `GET /orders/{id}` (MODIFIED - additive)

- Response gains `estimated_arrival_at`. Nothing else changes.

### Python

These are the contracts handed to the AI for each slice. Signatures and pre / post conditions are to be kept as written unless this document is updated first.

```python
# src/clock.py (baseline, unchanged)
Clock = Callable[[], datetime]

def utc_now() -> datetime:    # the only function that calls datetime.now()
    return datetime.now(UTC)

# App:   create_app(db_path, clock=utc_now) -> app.state.clock -> routes/deps.py AppClock
# Tests: create_app(db_path, clock=lambda: FIXED_NOW), or a clock the test can move
```

```python
# src/tracking/status_flow.py
from src.models import OrderStatus   # baseline StrEnum, reused (not redefined)

ALLOWED_TRANSITIONS: dict[OrderStatus, frozenset[OrderStatus]]
TERMINAL: frozenset[OrderStatus]  # {DELIVERED, CANCELLED}

def parse_status(value: str) -> OrderStatus:
    """Raises InvalidRequestError("UNKNOWN_STATUS") for anything that is not exactly one of the six values (case-sensitive)."""

def validate_transition(order_id: int, current: OrderStatus, target: OrderStatus) -> None:
    """
    Pre:  both are OrderStatus values. order_id is used only in the error message.
    Post: returns None if target is in ALLOWED_TRANSITIONS[current].
          raises ConflictError("CANCEL_NOT_ALLOWED") if target is CANCELLED and current is PREPARING, READY, or PICKED_UP.
          raises ConflictError("INVALID_TRANSITION") for everything else.
    Ex:   (PLACED, PREPARING) -> ok      (PLACED, CANCELLED) -> ok
          (PREPARING, CANCELLED) -> CANCEL_NOT_ALLOWED
          (DELIVERED, CANCELLED) -> INVALID_TRANSITION
          (READY, READY) -> INVALID_TRANSITION
    """

def next_status(current: OrderStatus) -> OrderStatus | None:
    """The forward (non-cancel) step. None for DELIVERED and CANCELLED. Used by the simulator."""
```

```python
# tracking/eta.py
EARTH_RADIUS_KM = 6371.0
DEFAULT_DISTANCE_KM = 3.0
MINUTES_PER_KM = 3          # 20 km/h
PICKUP_WAIT_MINUTES = 5

def distance_km(rest_lat, rest_lng, dest_lat: float | None, dest_lng: float | None) -> float:
    """Haversine distance rounded to 2 decimals. DEFAULT_DISTANCE_KM if dest is None.
    Ex: (0,0)->(0,0) = 0.0     (0,0)->(1,0) = 111.19     dest None = 3.0"""

def travel_minutes(distance: float) -> int:
    """ceil(round(distance, 2) * MINUTES_PER_KM).
    Ex: 0 -> 0    3.0 -> 9    3.01 -> 10    4.0 -> 12"""

def compute_eta(status: OrderStatus, changed_at: datetime,
                prep_minutes: int, distance: float) -> datetime | None:
    """changed_at + remaining minutes for status (see ETA Model). None for DELIVERED / CANCELLED."""
```

```python
# src/services/tracking.py (plain functions, like src/services/orders.py)
def start_tracking(conn, order_id: int, restaurant_id: int, placed_at: datetime,
                   delivery_lat: float | None, delivery_lng: float | None) -> None:
    """Writes the order_tracking row (coordinates + first ETA) and the PLACED history entry.
    Called by place_order() inside its `with conn:`, with the same clock value as created_at."""

def change_status(conn, clock: Clock, order_id: int, raw_status: str) -> None:
    """parse -> load -> validate -> clock() -> compute_eta -> one transaction: update_status_if + add_history.
    Raises InvalidRequestError, NotFoundError, or ConflictError. The route then returns
    services/orders.get_order() (tracking does not import the orders service, avoiding a circular import)."""

def get_tracking(conn, order_id: int) -> dict: ...
```

```python
# src/repository/tracking.py (returns dicts, like src/repository/orders.py)
def get_restaurant_for_eta(conn, restaurant_id) -> dict | None   # avg_prep_minutes, lat, lng
def insert_tracking(conn, order_id, delivery_lat, delivery_lng, eta: str) -> None
def get_order_for_tracking(conn, order_id) -> dict | None
    # status, estimated_arrival_at, delivery lat/lng, restaurant avg_prep_minutes + lat/lng
def update_status_if(conn, order_id, expected: str, new: str, eta: str | None) -> bool
    # UPDATE orders SET status = ? WHERE id = ? AND status = ?   -> True if exactly 1 row changed;
    # then UPDATE order_tracking SET estimated_arrival_at = ? for that order
def add_history(conn, order_id, status: str, changed_at: str) -> None
def list_history(conn, order_id) -> list[dict]                    # ORDER BY changed_at, id
```

## Data Changes

```sql
-- Appended to the end of src/schema.sql. Existing CREATE TABLE statements are not changed.

-- One row per restaurant (1:1 with restaurants)
CREATE TABLE IF NOT EXISTS restaurant_locations (
    restaurant_id  INTEGER PRIMARY KEY REFERENCES restaurants (id),
    lat            REAL    NOT NULL,
    lng            REAL    NOT NULL       -- seed data gets real Manhattan coordinates
);

-- One row per order (1:1 with orders)
CREATE TABLE IF NOT EXISTS order_tracking (
    order_id              INTEGER PRIMARY KEY REFERENCES orders (id),
    delivery_lat          REAL    NULL,
    delivery_lng          REAL    NULL,
    estimated_arrival_at  TEXT    NULL    -- ISO 8601 UTC, NULL once terminal
);

CREATE TABLE IF NOT EXISTS order_status_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    order_id    INTEGER NOT NULL REFERENCES orders (id),
    status      TEXT    NOT NULL CHECK (status IN
                  ('PLACED','PREPARING','READY','PICKED_UP','DELIVERED','CANCELLED')),
    changed_at  TEXT    NOT NULL            -- ISO 8601 UTC
);
CREATE INDEX IF NOT EXISTS idx_status_history_order ON order_status_history (order_id, id);
```

- **Why new tables instead of new columns:** the baseline's `schema.sql` rule is "add new tables and indexes at the end; never change a statement that has already shipped". SQLite's `ALTER TABLE ... ADD COLUMN` fails if run twice, so it can't go in a schema that runs on every start. New 1:1 tables keep the schema idempotent and the baseline tables untouched.
- `orders.status` remains the single source of truth for the current status. The history table is a log of how it got there. The latest history entry must always match `orders.status`, and that is enforced by writing the status, the history entry, and the `order_tracking` ETA in the same transaction (TRK-08).
- The `CHECK` constraint on status is a second line of defense. The service is still the place where statuses are validated.

## ETA Model

`estimated_arrival_at = changed_at + remaining minutes`, where `changed_at` is the time the order entered its current status, and remaining minutes depends on that status:

| Status | Remaining minutes | Reasoning |
|---|---|---|
| `PLACED` | prep + travel | Kitchen has not started yet. |
| `PREPARING` | prep + travel | Prep clock restarts when the kitchen actually starts, so a slow start pushes the ETA out. |
| `READY` | `PICKUP_WAIT_MINUTES` (5) + travel | Food is done; waiting on the driver. |
| `PICKED_UP` | travel | Driver is on the way. |
| `DELIVERED` | none, ETA is null | Arrived. The `DELIVERED` history entry is the actual arrival time. |
| `CANCELLED` | none, ETA is null | Not arriving. |

- **prep** = the restaurant's `avg_prep_minutes`.
- **travel** = `travel_minutes(distance_km(...))`.

**Worked example** (this exact example is to be used as a test in Slice 7): restaurant prep 20 minutes, delivery distance 4.00 km, so travel is 12 minutes.

| Event | Clock time | ETA |
|---|---|---|
| Order `PLACED` | 12:00 | 12:32 |
| Moved to `PREPARING` | 12:05 | 12:37 |
| Moved to `READY` | 12:25 | 12:42 |
| Moved to `PICKED_UP` | 12:31 | 12:43 |
| Moved to `DELIVERED` | 12:44 | null |

> **Note:** The distance is rounded to 2 decimal places before multiplying so floating point noise can't add a minute. Without it, a distance that should be exactly 3.00 km could come out as 3.0000000001 and turn 9 minutes into 10.

## Status Change - Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant D as simulate_driver.py
    participant R as routes/orders.py
    participant S as services/tracking.py
    participant F as tracking/status_flow.py
    participant E as tracking/eta.py
    participant C as Clock
    participant P as repository/tracking.py
    participant DB as SQLite
    participant U as Customer client

    D->>R: PATCH /orders/7/status {"status":"READY"}
    R->>S: change_status(conn, clock, 7, "READY")
    S->>F: parse_status("READY")
    S->>P: get_order_for_tracking(7)
    P->>DB: SELECT order + restaurant + location + tracking
    DB-->>P: status=PREPARING, prep=20, coords
    S->>F: validate_transition(7, PREPARING, READY)
    S->>C: clock()
    C-->>S: 12:25
    S->>E: distance_km(restaurant lat/lng, delivery lat/lng)
    E-->>S: 4.00 km
    S->>E: compute_eta(READY, 12:25, 20, 4.00)
    E-->>S: 12:42
    S->>DB: BEGIN
    S->>P: update_status_if(7, PREPARING, READY, 12:42)
    P->>DB: UPDATE orders ... WHERE id=7 AND status='PREPARING'
    alt 1 row changed
        P->>DB: UPDATE order_tracking SET estimated_arrival_at
        S->>P: add_history(7, READY, 12:25)
        S->>DB: COMMIT
        S-->>R: done
        R-->>D: 200 updated order (services/orders.get_order)
    else 0 rows changed (someone else moved it first)
        S->>DB: ROLLBACK
        S-->>R: ConflictError INVALID_TRANSITION
        R-->>D: 409 INVALID_TRANSITION
    end

    loop every poll_after_seconds while not terminal
        U->>R: GET /orders/7/tracking
        R->>S: get_tracking(conn, 7)
        S->>P: get_order_for_tracking(7), list_history(7)
        S-->>U: 200 {status, estimated_arrival_at, history, poll_after_seconds}
    end
```

> **Note:** The tracking endpoint actually lives in `src/routes/tracking.py`. It is drawn on the same lifeline here to keep the diagram readable.

## Status Flow - State Diagram

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> PREPARING
    PLACED --> CANCELLED
    PREPARING --> READY
    READY --> PICKED_UP
    PICKED_UP --> DELIVERED
    DELIVERED --> [*]
    CANCELLED --> [*]
```

## Error Handling

- The domain and service raise the baseline's error classes from `src/errors.py`. Each carries a code and a message, and no HTTP status:

| Error code | Raised as | HTTP (mapped in `routes/error_handlers.py`) |
|---|---|---|
| `UNKNOWN_STATUS` | `InvalidRequestError` (baseline) | 422 |
| `INVALID_COORDINATES` | `InvalidRequestError` (baseline) | 422 |
| `ORDER_NOT_FOUND` | `NotFoundError` (baseline) | 404 |
| `INVALID_TRANSITION` | `ConflictError` (NEW, subclass of `AppError`) | 409 |
| `CANCEL_NOT_ALLOWED` | `ConflictError` (NEW, subclass of `AppError`) | 409 |

- `CANCEL_NOT_ALLOWED` and `INVALID_TRANSITION` are raised with the order id and the current status in the message, so it can say where the order actually is. The `CANCEL_NOT_ALLOWED` message is written for the customer to read as-is (TRK-04), Ex: *"Order 7 can no longer be cancelled. The restaurant has already started on it (current status: PREPARING)."*
- `routes/error_handlers.py` gets one new handler for `ConflictError`, next to the baseline handlers. Every error uses the baseline body `{"error": {"code", "message"}}`. Routes do not build error responses by hand.
- Any other exception inside a status change rolls the transaction back, so the order is left exactly as it was (TRK-08).

## Concurrency

- The baseline has no locking. Two status tools could read `PREPARING` at the same time and both try to move the order to `READY`, which would write two `READY` history entries.
- `update_status_if()` only updates the row if the status is still the one the service read (`WHERE id = ? AND status = ?`). Whoever commits second changes 0 rows, gets `ConflictError` `INVALID_TRANSITION`, and nothing else is written (TRK-07).
- This is tested by calling the service with a stale expected status directly, not by trying to make two real threads race. A thread race test would be flaky and would not prove anything extra.

## ADR-001: Live updates by client polling instead of server-sent events

| | |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-10-24 |
| **Criteria affected** | TRK-09, TRK-11, TRK-12 |

### Context

The assignment requires live updates "by polling or by server-sent events." Customers need to see a status change within a few seconds of it happening. The app is a single FastAPI process with SQLite and synchronous database access. Status changes come in through `PATCH /orders/{id}/status`, and there is no message bus or pub/sub between that request and anything else. Everything built has to be testable from a clean clone with pytest, and every line has to be explainable.

### Options Considered

1. Client polling of `GET /orders/{id}/tracking`, with a `poll_after_seconds` hint in the response.
2. Server-sent events on a new `GET /orders/{id}/tracking/stream` endpoint, either using Starlette's built-in `StreamingResponse` or the `sse-starlette` package.
3. WebSockets.
4. Long polling (the server holds the request open until the status changes or a timeout passes).

### Decision

**Option 1:** client polling with a `poll_after_seconds` hint.

### Reasoning

- The tracking endpoint is already required by the assignment. Polling reuses it, so there is no second endpoint and no second response format to keep in sync.
- Since there is no pub/sub, an SSE endpoint would still have to check the database in a loop on the server for each open connection. That is the same polling, just moved into the server, with a held-open connection on top of it. It adds async generator code and disconnect handling for no real gain at this scale.
- `sse-starlette` would be a new dependency. WebSockets need a WebSocket library under uvicorn (`websockets` or `wsproto`), which is also a new dependency. Polling needs nothing new.
- Polling is deterministic to test: call the endpoint, assert on the JSON. Testing a stream with `TestClient` means reading partial chunks and dealing with timing, which is the kind of test that passes on my machine and fails somewhere else.
- WebSockets are two-way. Tracking is one-way (server to customer), so that half of the protocol would go unused.
- Long polling needs a way for the PATCH request to wake up the waiting GET requests, which is the same missing pub/sub problem as SSE, plus timeout handling.
- `poll_after_seconds` lets the server tell the client when to stop (`null` once terminal) and lets the interval be changed later without changing clients.

### Trade-offs Accepted

- A customer can see a status change up to 5 seconds late. For food delivery measured in tens of minutes, that is fine.
- Every active order being watched costs one request every 5 seconds even when nothing changed. At class-project scale this does not matter. At real scale it would be the first thing to revisit.
- Nothing forces a client to respect `poll_after_seconds`. Rate limiting is out of scope.

### What Would Change This Decision

- A requirement for sub-second updates, or a large number of customers watching at once.
- Adding a message broker or an in-process event bus, which would make SSE actually push-based. If that happens, a `/tracking/stream` endpoint could be added on top of `services/tracking.get_tracking()` without touching the status flow or the ETA code.

## Smaller Decisions (not ADRs)

- **ETA is stored** (in the order's `order_tracking` row) at the time of each status change instead of computed on every read. The assignment says the ETA is "recomputed when the status changes," and storing it makes that observable and testable: an invalid transition must leave the stored ETA unchanged (TRK-03).
- **Coordinates are optional** on `POST /orders` (TRK-16). Without them the default 3.0 km is used.
- **Haversine over a flat x / y grid.** The data uses real latitude / longitude and haversine is one small function using only `math`. It is tested against a known value (1 degree of latitude = 111.19 km at R = 6371 km).
- **The simulator talks to the API over HTTP** and never opens the database. That way it goes through the same rules every other status tool does, and it doubles as an end-to-end check of the feature.

## Testing Approach

- pytest for everything. Ruff for linting and formatting (`ruff check .` and `ruff format --check .`).
- Every acceptance criterion gets at least one test, and the test name includes the criterion ID (Ex: `test_trk03_skipped_status_is_rejected`). The full mapping is to be in [tasks.md](tasks.md).
- Domain tests (status flow, ETA) are table driven and cover the boundaries: every one of the 36 from / to pairs for the status flow, and 0 / 3.00 / 3.01 km for travel time.
- API tests use FastAPI's `TestClient`, a fresh temporary SQLite database per test, and a fixed clock passed to `create_app(db_path, clock=...)` (the baseline `client` fixture). A test that needs time to move passes its own clock. No test reads the real time.
- Every "change nothing" criterion is tested by reading the status, history, and ETA before and after the rejected request and asserting they are identical, not just by checking the status code.
- Before each slice is committed, the rule under test is broken on purpose (Ex: add `READY` to `PLACED`'s allowed set) and at least one test must fail. If none fail, the tests are not proving anything and the slice is not done.

## Dependencies

- No new runtime dependencies. The status flow, ETA, and simulator use only the standard library (`enum`, `math`, `datetime`, `argparse`, `urllib.request`, `json`).
- Dev dependencies: `ruff` (linter / formatter) and `httpx` (required by FastAPI's `TestClient`, if the baseline does not already have it). Both are to be checked on PyPI by exact name before installing, and pinned in the requirements file.

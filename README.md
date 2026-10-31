# MiniDash

A small food-delivery REST API (FastAPI + SQLite). Customers browse restaurants and menus, then place and follow orders.

This repository is a CSCI-665 assignment. The baseline (the five endpoints below) was generated with an AI assistant from the assignment's Appendix C prompt and reviewed before use; see `AI_LOG.md`. The feature track added on top of it is **Track C: Live Order Tracking**: the status flow with history, the ETA, the tracking endpoint, and a driver simulator. Its specification is in `docs/` (`requirements.md`, `design.md`, `tasks.md`), and `docs/verification.md` explains how to check each part by hand.

## Requirements

- Python 3.11 or newer (developed and tested with 3.11.0). On Windows with several Pythons installed, `py -3.11 -m venv .venv` picks 3.11.
- Windows PowerShell commands are shown; on macOS/Linux use `.venv/bin/python` instead of `.venv\Scripts\python`.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## Run the app

```powershell
.venv\Scripts\python -m uvicorn src.main:app --reload
```

The API listens on http://127.0.0.1:8000; interactive docs are at http://127.0.0.1:8000/docs. The front-end page is at http://127.0.0.1:8000/ (see [Front-end page](#front-end-page)).

On first start the app creates `minidash.db` in the current folder and seeds five restaurants. Set `MINIDASH_DB` to use a different file. Delete the file to start over.

**Quick start (Windows):** `run.bat` does the above in one step: it starts the app with `--reload` on `minidash.db` and opens the page in the browser. `run.bat fresh` deletes the database first (five restaurants, no orders). Double-click it, or in PowerShell type `.\run.bat` (PowerShell does not run files from the current folder by bare name). Stop the server with Ctrl+C.

## Run the tests and the linter

```powershell
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
```

Each test gets its own temporary database and a fixed clock, so the tests never touch `minidash.db` and don't depend on the current time.

To check each feature slice by hand (expected values, a mutation to try, and a live check), follow [docs/verification.md](docs/verification.md).

## Endpoints

| Method | Path | Purpose | Success |
|---|---|---|---|
| GET | `/restaurants` | List restaurants: name, cuisine, opening hours (`opens_at`/`closes_at`, `HH:MM`), average prep time | 200 |
| GET | `/restaurants/{id}/menu` | Menu items (id, name, price in cents) for one restaurant | 200 |
| POST | `/orders` | Place an order; returns the new order with its estimated arrival time | 201 |
| GET | `/orders/{id}` | One order with its items, totals, status, and estimated arrival time | 200 |
| PATCH | `/orders/{id}/status` | Move the order to its next status (the status flow below); returns the updated order | 200 |
| GET | `/orders/{id}/tracking` | Live tracking: current status, ETA, every status change so far, and when to ask again | 200 |
| GET | `/` | The front-end page (HTML). Not part of the API, so it is not listed in `/docs` | 200 |

**Place an order**

```json
POST /orders
{
  "restaurant_id": 1,
  "items": [{"menu_item_id": 1, "quantity": 2}, {"menu_item_id": 3, "quantity": 1}],
  "address": "16 W 61st St, New York, NY",
  "delivery_lat": 40.7713,
  "delivery_lng": -73.9832
}
```

Rules: 1–50 items, quantity 1–100 per item, address 1–200 characters after trimming, and every item must be on that restaurant's menu. `delivery_lat` and `delivery_lng` are optional: send both or neither, with latitude from -90 to 90 and longitude from -180 to 180 (limits included). The order starts as `PLACED`, and each line keeps the price at order time.

Order responses (from `POST /orders`, `GET /orders/{id}` and `PATCH /orders/{id}/status`) include `estimated_arrival_at` (ISO 8601, UTC, e.g. `"2026-10-30T12:29:00Z"`). It is recomputed every time the status changes: the time of that change plus the minutes still to go for the new status.

| Status | Minutes added to the time of the change |
|---|---|
| `PLACED`, `PREPARING` | prep + travel |
| `READY` | 5 (waiting for the driver) + travel |
| `PICKED_UP` | travel |
| `DELIVERED`, `CANCELLED` | none: `estimated_arrival_at` is `null` |

Prep is the restaurant's average prep time. Travel is 3 minutes per km, rounded up to a whole minute; the distance is the straight-line (haversine) distance from the restaurant to the delivery coordinates, rounded to 0.01 km, or 3.0 km (9 minutes) for an order without coordinates. A rejected status change leaves the ETA as it was.

**Update status**

```json
PATCH /orders/1/status
{"status": "PREPARING"}
```

Status values: `PLACED`, `PREPARING`, `READY`, `PICKED_UP`, `DELIVERED`, `CANCELLED` (exact, uppercase). Only these changes are allowed:

```
PLACED -> PREPARING -> READY -> PICKED_UP -> DELIVERED
PLACED -> CANCELLED
```

`DELIVERED` and `CANCELLED` are final. Anything else (the same status again, skipping a step, going backwards, or leaving a final status) is rejected and changes nothing. Each allowed change is recorded in the order's status history with the time it happened. Checks run in this order: unknown status (422), unknown order (404), then the transition (409).

**Track an order**

```json
GET /orders/1/tracking
{
  "order_id": 1,
  "status": "PREPARING",
  "estimated_arrival_at": "2026-10-30T12:34:00Z",
  "history": [
    {"status": "PLACED", "changed_at": "2026-10-30T12:00:00Z"},
    {"status": "PREPARING", "changed_at": "2026-10-30T12:05:00Z"}
  ],
  "poll_after_seconds": 5
}
```

`history` is oldest first (changes with the same time are listed in the order they were made), and its first entry is always `PLACED`. Clients poll this endpoint for live updates: `poll_after_seconds` is `5` while the order is active, and `null` once it is `DELIVERED` or `CANCELLED`, meaning stop polling (see ADR-001 in `docs/design.md` for why polling was chosen). An unknown order is `404 ORDER_NOT_FOUND`.

**Simulate a driver**

`scripts/simulate_driver.py` moves one order forward to `DELIVERED` through the API, the way a restaurant and driver would. With the app running, in a second terminal:

```powershell
.venv\Scripts\python -m scripts.simulate_driver 1 --delay 1
```

It reads the order from `GET /orders/{id}/tracking`, then sends one `PATCH` per step (`PREPARING`, `READY`, `PICKED_UP`, `DELIVERED`), waiting `--delay` seconds (default 2) before each one and printing each new status and ETA. It never sends `CANCELLED`. If the order is already `DELIVERED` or `CANCELLED`, it says so and exits with code 0. If the API returns an error (for example, another tool moved the order first) or can't be reached, it prints the error and exits with code 1. `--base-url` points it at another server (default `http://127.0.0.1:8000`).

**Errors** always have this shape:

```json
{"error": {"code": "ORDER_NOT_FOUND", "message": "Order 42 does not exist."}}
```

| Status | Code | When |
|---|---|---|
| 404 | `RESTAURANT_NOT_FOUND` | The restaurant in the URL doesn't exist |
| 404 | `ORDER_NOT_FOUND` | The order in the URL doesn't exist |
| 409 | `INVALID_TRANSITION` | The status change isn't in the status flow, or another update changed the order first |
| 409 | `CANCEL_NOT_ALLOWED` | `CANCELLED` was requested after the restaurant started (`PREPARING`, `READY`, `PICKED_UP`); the message can be shown to the customer |
| 422 | `UNKNOWN_RESTAURANT` | The order body names a restaurant that doesn't exist |
| 422 | `INVALID_MENU_ITEM` | An item isn't on that restaurant's menu |
| 422 | `UNKNOWN_STATUS` | The status isn't one of the six values |
| 422 | `INVALID_COORDINATES` | Only one of `delivery_lat` / `delivery_lng` was sent, or one is out of range (including `NaN` / `Infinity`) |
| 422 | `VALIDATION_ERROR` | The body or a path parameter has the wrong shape or is out of range (`details` lists the problems) |

## Front-end page

A single page (`src/static/index.html`, plain HTML and JavaScript, nothing to install) that runs the whole feature in a browser. It is served by the app itself, so open it **from the running app**, not from disk:

1. Start the app: `.venv\Scripts\python -m uvicorn src.main:app`
2. Open http://127.0.0.1:8000/ in a browser.
3. Pick a restaurant, set quantities, enter an address, and press **Place order**. **Order Information** (Section 3) shows the restaurant, the order number, the address, each item, the subtotal, and the total rounded to the nearest 5 cents (no tax). **Tracking** (Section 4) starts right away and refreshes every 5 seconds on its own.
4. Move the order along from a second terminal, with the number shown as "Order #N":

   ```powershell
   .venv\Scripts\python -m scripts.simulate_driver N --delay 6
   ```

   Each new status shows up on the page within about 5 seconds; at `DELIVERED` the page shows **Delivered** and stops polling.
5. To see an earlier order, type its number into the **Order #** box at the top right and press **Show** or Enter.

The page only calls the existing API (`GET /restaurants`, `GET /restaurants/{id}/menu`, `POST /orders`, `GET /orders/{id}`, `GET /orders/{id}/tracking`); it never changes an order's status. It sends no delivery coordinates, so orders from the page use the default 3.0 km. The rounded total is display only; the stored order keeps its exact total.

**Testing limit, stated plainly:** pytest does not run the page's JavaScript, and Ruff does not check HTML or JavaScript. `tests/test_page.py` checks that the page is served, that the API's paths are unchanged, two source rules (no outside resources, no HTML written from data), and the contract between the page's script and the API (the endpoints it calls exist; the fields it reads are in the responses). The page's behavior in the browser is checked by hand, with the steps in `docs/verification.md` (Slice 10).

## Project layout

```
src/
  main.py            uvicorn entry point
  app.py             create_app(db_path, clock): wires the routers, error handlers, and DB
  routes/            HTTP layer: request parsing, response models, error-to-HTTP mapping; pages.py serves the page
  static/index.html  the front-end page
  services/          business rules
  repository/        all SQL (parameterized)
  models.py          request/response models and OrderStatus
  errors.py          domain errors raised by services
  clock.py           injectable clock
  db.py, schema.sql  connection setup and schema
  seed.py            the five seeded restaurants and their menus
scripts/             simulate_driver.py: driver simulator (talks to the API over HTTP only)
tests/               pytest suite
docs/                requirements, design, tasks (feature track)
AI_LOG.md            AI usage log
run.bat              Windows quick start: run the app and open the page (`run.bat fresh` starts from an empty database)
CLAUDE.md            AI assistant rules file
```

There's no authentication; that's out of scope for this assignment.

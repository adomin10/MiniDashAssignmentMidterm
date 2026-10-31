# MiniDash - Track C: Live Order Tracking (Stretch Goal: Front-End Page)

## design_frontend.md

## Overview

- This document covers how the front-end page is to be built: which components are touched, the route that serves the page, how the page talks to the API, how its polling loop works, and the one design decision recorded as ADR-002.
- The requirements this design satisfies are in [requirements_frontend.md](requirements_frontend.md) (`TRK-25` through `TRK-48`). The core feature's [design.md](design.md) still applies and is not changed by this document, except for the one diagram note listed under [Components Touched](#components-touched).
- The page is a client of the API, just like the driver simulator. It only talks over HTTP. The route layer gets one new router with one route. No service, repository, schema, database, or seed change is made.
- The page is built as one slice (see [tasks.md](tasks.md)).

> **Note:** Checked against the code (2026-10-30). The code lives under `src/` (not `src/minidash/`), and routers are registered in `create_app()` in `src/app.py`. The response fields the page reads are exactly: restaurants `id`, `name`, `cuisine`, `opens_at`, `closes_at`, `avg_prep_minutes`; menu items `id`, `name`, `price_cents`; orders `id`, `address`, `total_cents` (`src/models.py`). Nothing answers `GET /` today. The driver simulator is run as `.venv\Scripts\python -m scripts.simulate_driver ORDER_ID [--delay SECONDS]` (default delay 2).

> **Review note (Claude, 2026-10-30): re-checked by running the code, at commit `82c08b2`.**
> - `GET /` today returns `404` with `{"detail": "Not Found"}`.
> - A throwaway app with exactly the route designed here (`FileResponse`, `include_in_schema=False`) returned `200`, `text/html; charset=utf-8`, with the file's bytes unchanged, using the installed Starlette 1.10.0 and no extra package (`aiofiles` is not needed). `/` was not in `app.openapi()["paths"]`.
> - `app.openapi()["paths"]` today is exactly the six paths written into `test_trk26_api_schema_unchanged` below.
> - The menu, prices, prep times and the V-04 example (2 × Tiramisu = `$17.00`; Nonna's Kitchen prep 25 -> placement + 34 min) match `src/seed.py`.

## Components Touched

| Component | Status | Layer | Responsibility |
|---|---|---|---|
| `src/static/index.html` | NEW | client | The whole page: markup, one small style block, and one script block. No other files. |
| `src/routes/pages.py` | NEW | route | `GET /` returning `index.html` as a `FileResponse`. Nothing else. |
| `src/app.py` | MODIFIED | core | `create_app()` includes the pages router. Nothing else. |
| `tests/test_page.py` | NEW | tests | The automated tests listed under [Testing Approach](#testing-approach). |
| `docs/verification.md` | MODIFIED | docs | A new Slice 10 section with the manual checks (steps and expected result for each), plus the Part A commit table and the test counts in Part A and Part B updated. |
| `docs/tasks.md` | MODIFIED | docs only | Slice 10 and the traceability rows for `TRK-25` through `TRK-48`. |
| `README.md` | MODIFIED | docs | How to open the page and run the demo, and the testing limit stated plainly. |
| `docs/requirements.md` | MODIFIED | docs only | The Out of Scope line about a front-end page and the Overview line about new endpoints point to `requirements_frontend.md`. |
| `docs/design.md` | MODIFIED | docs only | The "Customer client" box in the component diagram is relabelled "Customer client (src/static/index.html or any HTTP client)". |

**Not touched:** every existing route, service, repository, and schema; the database and seed data; the Clock; the driver simulator.

## Component Diagram

```mermaid
flowchart LR
    Browser([Browser])
    Sim([simulate_driver.py])

    subgraph Routes
        PG[routes/pages.py<br/>GET /]
        RR[routes/restaurants.py<br/>GET /restaurants<br/>GET /restaurants/id/menu]
        OR[routes/orders.py<br/>POST /orders<br/>PATCH /orders/id/status]
        TR[routes/tracking.py<br/>GET /orders/id/tracking]
    end

    FILE[static/index.html]
    REST[(services, repository,<br/>SQLite<br/>all unchanged)]

    Browser -->|1. load page| PG
    PG -->|FileResponse| FILE
    Browser -->|2. restaurants, menu| RR
    Browser -->|3. place order| OR
    Browser -->|4. poll tracking| TR
    Sim -->|PATCH status| OR
    Sim --> TR

    RR --> REST
    OR --> REST
    TR --> REST
```

> **Note:** The page and the simulator are both plain HTTP clients. The page never calls `PATCH`. The simulator is still the only thing that moves an order along during the demo.

## Interfaces

### HTTP

#### `GET /` (NEW)

- **200** with content type `text/html`. The body is `src/static/index.html`, unchanged.
- No query parameters and no request body.
- Registered with `include_in_schema=False`, so `/docs` still shows only the API (TRK-26).
- The file path is built from the module's own location (`Path(__file__).resolve().parent.parent / "static" / "index.html"`, which from `src/routes/pages.py` is `src/static/index.html`), so the page is found no matter which folder uvicorn is started from.
- **Criteria:** TRK-25, TRK-26.

#### Endpoints the page calls (all existing, all unchanged)

| Endpoint | Used for | Criteria |
|---|---|---|
| `GET /restaurants` | Restaurants panel | TRK-28 |
| `GET /restaurants/{id}/menu` | Menu list | TRK-29 |
| `POST /orders` | Place order | TRK-30 to TRK-34 |
| `GET /orders/{id}/tracking` | First load of the tracking panel and every poll | TRK-35 to TRK-44 |

`PATCH /orders/{id}/status` and `GET /orders/{id}` are never called by the page.

#### `POST /orders` body sent by the page

Field names as in the baseline's `OrderCreate` model in `src/models.py`:

```json
{
  "restaurant_id": 2,
  "items": [ { "menu_item_id": 5, "quantity": 2 } ],
  "address": "350 5th Ave, New York, NY",
  "delivery_lat": 40.7484,
  "delivery_lng": -73.9857
}
```

- `delivery_lat` and `delivery_lng` are left out entirely when both boxes are empty (TRK-32).
- Every call uses a relative path (Ex: `fetch("/restaurants")`), so the page only ever talks to the origin it was served from (TRK-27).

## Page Layout

```
+--------------------------------------------------------------+
| MiniDash                                                     |
+---------------------------+----------------------------------+
| 1. Restaurant             | 3. Tracking  Order #7            |
|  ( ) Lotus Garden Chinese |  Status: PREPARING               |
|      11:00-22:00 · 20 min |  ETA: 12:29 PM                   |
|  (•) Casa Verde   Mexican |                                  |
|      10:00-21:00 · 15 min |  [x] PLACED      12:05:03 PM     |
|  ...                      |  [x] PREPARING   12:05:06 PM     |
| 2. Menu                   |  [ ] READY                       |
|  Carne Asada Tacos        |  [ ] PICKED_UP                   |
|            $12.95  [ 0 ]  |  [ ] DELIVERED                   |
|  Chicken Burrito          |                                  |
|            $13.50  [ 2 ]  |  Updating every 5 s              |
|  Chips and Guacamole      |                                  |
|             $6.99  [ 0 ]  |                                  |
|  Address [_____________]  |                                  |
|  Lat/Lng [____] [____]    |                                  |
|  [ Place order ]          |                                  |
|                           |                                  |
|  Order #7 · $27.00        |                                  |
|  350 5th Ave, New York... |                                  |
|                           |                                  |
|  INVALID_COORDINATES: ... |                                  |
+---------------------------+----------------------------------+
```

> **Review note (Claude, 2026-10-30):** The sketch now uses the seeded data (`src/seed.py`), so it can be compared with the running page: Casa Verde (Mexican, 10:00-21:00, 15 min prep), 2 × Chicken Burrito at `1350` cents = `$27.00`, no coordinates (3.0 km = 9 travel minutes), `PREPARING` at 12:05:06 -> ETA 12:05 + 15 + 9 = **12:29 PM**. The original sketch used names and prices that are not in the seed data ("Pasta Place", "Taco Stand", "Burrito $8.50"). The layout itself is unchanged.

### Colors (TRK-48)

From the palette requirement in requirements_frontend.md: "Main color palette is to be red and white, with orange accents".

| Part | Color |
|---|---|
| Header | Red, a darker shade: `#C62828` |
| Header text | White |
| Main body | White |
| Main body text | Black |
| Main body accents and trims | Orange / Gold, for borders and trims only, never for text (orange text on white is hard to read) |
| Error text | Pure red: `#FF0000` |

> **Note (decided 2026-10-30):** Error text is pure red `#FF0000`; the header is the darker `#C62828`. Measured contrast against white (WCAG 2 formula): `#C62828` is 5.62:1, so the white header text on it meets the usual 4.5:1 minimum for normal text. `#FF0000` is 4.00:1, below that minimum; this is accepted for the error text. Orange is 2.0:1 to 2.7:1 (Ex: `#FF9800` is 2.16:1), which is why it is kept off text.

### Element IDs

These ids are the contract between the page and `tests/test_page.py`. Renaming one means updating this list first.

| Id | Holds | Criteria |
|---|---|---|
| `restaurant-list` | Restaurants panel list | TRK-28 |
| `menu-list` | Menu items with their quantity boxes | TRK-29 |
| `address-input`, `lat-input`, `lng-input` | Order form inputs | TRK-30, TRK-32 |
| `place-order-button` | Place order | TRK-30, TRK-33 |
| `form-message` | Messages and errors from the restaurants, menu, and order requests | TRK-31, TRK-45, TRK-46 |
| `order-summary` | Order id, total, and address after a `201` | TRK-34 |
| `tracking-order` | "Order #N" in the tracking heading (added in Slice 10: TRK-35 needs the order id shown, and no id held it) | TRK-35 |
| `tracking-status` | Current status | TRK-35 |
| `tracking-eta` | ETA, or Delivered / Cancelled | TRK-38, TRK-39 |
| `tracking-history` | The five steps, or the cancelled history | TRK-36, TRK-37 |
| `poll-state` | "Updating every N s", "Tracking ended", or the connection message | TRK-40 to TRK-42 |
| `tracking-error` | Errors from tracking requests | TRK-43 |

## JavaScript

One script block. No modules, no classes, plain functions and a few variables at the top.

### State

| Variable | Meaning |
|---|---|
| `selectedRestaurantId` | The restaurant currently picked, or `null`. |
| `activeOrderId` | The order being tracked, or `null`. |
| `pollTimer` | The pending `setTimeout` handle (next poll or network retry), or `null`. |
| `lastPollSeconds` | The last `poll_after_seconds` received. Starts at `null`. |
| `DEFAULT_RETRY_SECONDS = 5` | Only used when a network failure happens before any `poll_after_seconds` has been received (TRK-42). It matches TRK-11. |

### Functions

| Function | What it does | Criteria |
|---|---|---|
| `api(method, path, body)` -> Promise of `{ ok, status, data }` | The only place `fetch()` is called. It never throws. A network failure comes back as `{ ok: false, status: 0, data: null }`. Reading the body as JSON is inside the same guard: a body that is not JSON (Ex: a `500`'s plain-text `Internal Server Error`) comes back with `data: null`. | all |
| `describeError(result)` -> string | `"CODE: message"` for an error body (`data` has an `error` object); `"HTTP <status>: The request was rejected."` for any other error response, including FastAPI's own `404 {"detail": "Not Found"}` and a body that is not JSON; `"Could not reach the server."` for status `0`. | TRK-45, TRK-46 |
| `loadRestaurants()` | `GET /restaurants` and fill `restaurant-list`. | TRK-28 |
| `selectRestaurant(id)` | `GET /restaurants/{id}/menu` and fill `menu-list`. | TRK-29 |
| `placeOrder()` | Builds the body, does the TRK-31 check, disables the button while waiting, sends `POST /orders`, then calls `startTracking()` on `201`. | TRK-30 to TRK-34 |
| `startTracking(orderId)` | Clears any pending `pollTimer`, sets `activeOrderId`, clears the tracking panel, and calls `pollOnce(orderId)` right away. | TRK-35, TRK-44 |
| `pollOnce(orderId)` | One `GET /orders/{id}/tracking`, then decides what happens next (see [Polling Rules](#polling-rules)). | TRK-40 to TRK-44 |
| `renderTracking(data)` | Fills `tracking-status`, `tracking-eta`, and `tracking-history`. | TRK-36 to TRK-39 |
| `formatTime(iso, withSeconds)` -> string | `new Date(iso)` shown with `toLocaleTimeString` in local time. The fraction of a second is first cut to 3 digits (`iso.replace(/(\.\d{3})\d+/, "$1")`): the running app's timestamps have 6 (Ex: `…T02:35:45.295354Z`), and the JavaScript date format only defines 3. | TRK-38 |
| `formatDollars(cents)` -> string | `"$" + (cents / 100).toFixed(2)`. | TRK-29, TRK-34 |
| `addText(parent, tag, text)` | Creates one element, sets its `textContent`, and appends it. Every value from the API or the customer goes on screen through this function or a direct `textContent` assignment. | TRK-47 |

> **Note:** Checked with Node 26 (2026-10-30): `"$" + (cents / 100).toFixed(2)` gives `$8.50`, `$8.99`, `$14.50`, `$17.00` and `$0.00` for `850`, `899`, `1450`, `1700` and `0`.

### Polling Rules

- Polling uses `setTimeout`, not `setInterval`. The next request is only scheduled after the last response has been handled, so there is never more than one tracking request waiting (TRK-40), and the wait is read fresh from every response, so the server controls the interval.

| Response | What the page does | Criteria |
|---|---|---|
| `200`, `poll_after_seconds` is a number | Render, save `lastPollSeconds`, schedule `pollOnce(orderId)` after that many seconds. | TRK-40 |
| `200`, `poll_after_seconds` is `null` | Render, set `poll-state` to "Tracking ended", schedule nothing. | TRK-41 |
| Network failure (status `0`) | Leave the last rendering on screen, show the connection message in `poll-state`, schedule `pollOnce(orderId)` after `lastPollSeconds`, or `DEFAULT_RETRY_SECONDS` if it is still `null`. | TRK-42 |
| Any other error response | Show `describeError()` in `tracking-error` and schedule nothing. | TRK-43 |

- Every `pollOnce()` call is given the order id it was started for. When its response arrives, if that id no longer equals `activeOrderId`, the response is thrown away and nothing is rendered or scheduled. This is what keeps an old order's late response from overwriting a new order (TRK-44).

## Polling - Sequence Diagram

```mermaid
sequenceDiagram
    autonumber
    participant U as Customer
    participant P as Page (index.html)
    participant A as API
    participant S as simulate_driver.py

    U->>A: open http://127.0.0.1:8000/
    A-->>U: 200 text/html (the page)
    P->>A: GET /restaurants
    A-->>P: 200 [restaurants]
    U->>P: pick a restaurant
    P->>A: GET /restaurants/2/menu
    A-->>P: 200 [menu items]
    U->>P: quantities, address, Place order
    P->>A: POST /orders
    A-->>P: 201 {id: 7, total_cents, address, ...}
    P->>A: GET /orders/7/tracking
    A-->>P: 200 {status: PLACED, poll_after_seconds: 5}

    S->>A: PATCH /orders/7/status (PREPARING, READY, ...)

    loop while poll_after_seconds is a number
        P->>P: wait poll_after_seconds (setTimeout)
        P->>A: GET /orders/7/tracking
        A-->>P: 200 {status, estimated_arrival_at, history, poll_after_seconds}
        P->>P: render with textContent only
    end

    A-->>P: 200 {status: DELIVERED, estimated_arrival_at: null, poll_after_seconds: null}
    P->>P: stop polling, show "Tracking ended"
```

## Polling - State Diagram

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> Requesting: order placed (201)
    Requesting --> Waiting: 200, poll_after_seconds is a number
    Waiting --> Requesting: timer fires
    Requesting --> Ended: 200, poll_after_seconds is null
    Requesting --> Retrying: network failure
    Retrying --> Requesting: timer fires (last interval)
    Requesting --> Stopped: error response
    Waiting --> Requesting: new order placed (old timer cleared)
    Retrying --> Requesting: new order placed (old timer cleared)
    Ended --> Requesting: new order placed
    Stopped --> Requesting: new order placed
```

> **Note:** A new order can also be placed while a request is in the Requesting state. The old request is not cancelled; its response is thrown away by the `activeOrderId` check in [Polling Rules](#polling-rules).

## Display Rules

- History times are shown with seconds (Ex: 12:05:03 PM). With the simulator's short delay, several steps happen in the same minute, and minutes alone would make them look identical.
- The ETA is shown to the minute (Ex: 12:41 PM), since it is an estimate. Seconds are dropped, not rounded.
- Restaurant opening hours are shown exactly as the API returns them. They are restaurant hours, not UTC timestamps, so they are not converted.
- Prices and totals come from integer cents and are only divided by 100 for display. The page never adds up prices.
- A quantity box whose value is not a whole number of 1 or more is treated as 0 and left out of the order (TRK-30, TRK-31). The check is `Number.isInteger(Number(box.value))` and 1 or more, never `parseInt`, which would turn `"2.5"` into `2`.
- The coordinate boxes are number inputs (`step="any"`). A box the browser reads as empty, including one holding text it cannot read as a number, is treated as empty (TRK-32). Empty means `box.value === ""`, checked before any conversion: `Number("")` is `0`, so converting first would send an empty box as the coordinate `0`.

## Error Handling

- All requests go through `api()`, which never throws, so one failed request can't stop the rest of the page from working.
- Restaurant, menu, and order form errors go in `form-message`. Tracking errors go in `tracking-error`. Each is cleared the next time its own kind of request succeeds.
- The page has no `try` / `catch` around rendering beyond `api()`. If rendering fails, that is a bug to be fixed, not hidden.
- Server side, `GET /` has no error handling of its own. If `index.html` is missing, `test_trk25_root_serves_html_page` fails, which is where that should be caught.

## ADR-002: Serve the page from FastAPI on the same origin

| | |
|---|---|
| **Status** | Accepted |
| **Date** | 2026-10-30 |
| **Criteria affected** | TRK-25, TRK-26, TRK-27 |

### Context

The page has to call the API from a browser. Browsers block a page from reading responses from another origin unless the server sends CORS headers, and the baseline sends none. Everything built has to be testable with pytest from a clean clone, add no dependencies, and be explainable line by line. The page is a single file.

### Options Considered

1. One `GET /` route that returns `src/static/index.html` with `FileResponse`. The page and the API share an origin.
2. Mount the static folder with `StaticFiles` (`app.mount`) and open the page at `/static/index.html`.
3. Open `index.html` straight from disk (`file://`) or from a separate server such as `python -m http.server`, and add `CORSMiddleware` to the API.
4. Return the page as a Python string from the route with `HTMLResponse`.

### Decision

**Option 1:** one `GET /` route returning the file with `FileResponse`.

### Reasoning

- Same origin means no CORS at all. The browser treats the page's `fetch` calls like any other same-site request, and the existing endpoints' responses stay exactly as they are (TRK-26).
- Option 3 adds middleware that changes the response headers of every existing endpoint just to serve one page. Opening from `file://` also gives the page an origin of `"null"`, which would need a loose CORS setting to allow.
- Option 2 serves a whole folder to serve one file, puts the page at `/static/index.html` instead of `/`, and makes any file later dropped into that folder public.
- Option 4 keeps the HTML and JavaScript inside a Python string: no editor support for either, quote escaping that is easy to get wrong, and a very long string in a file Ruff checks.
- Option 1 is a few lines, is tested with `TestClient` like every other route, and `FileResponse` already ships with FastAPI, so nothing new is installed.

### Trade-offs Accepted

- `GET /` now belongs to the page. If the API ever needs a root endpoint, the page moves.
- The page only works when it is served by the app. Opening the file straight from disk will load the page but every API call will fail. The README says to open `http://127.0.0.1:8000/`.
- The route serves exactly one file. Splitting the page into separate `.js` and `.css` files would mean adding a route per file.

### What Would Change This Decision

- The page growing into several files, which would make Option 2 the better fit.
- Hosting the page somewhere other than the API server, which would bring CORS back in.

## Smaller Decisions (not ADRs)

- **Plain HTML and vanilla JavaScript in one file.** No framework, no build step, no npm. Every line can be read and explained, and nothing is installed.
- **No status buttons on the page.** Status changes belong to the restaurant and driver tools, and the simulator already plays that part. A button would blur the customer-facing scope.
- **No "track an order by id" box.** Declined. The demo flows from placing an order on the page.
- **`textContent` only, never `innerHTML`,** for anything from the API or the customer (TRK-47). Data from the database or a typed address can't turn into markup.
- **The page shows what the server says and does not repeat the server's rules.** ETA, pricing, coordinate checks, address checks, and the status flow each live in one place, the server, so the page can't drift out of step with them.
- **`GET /` is left out of the API schema** so `/docs` stays a clean picture of the API.
- **An empty inline icon** (`<link rel="icon" href="data:,">` in `index.html`, decided 2026-10-30). Without it, browsers ask for `/favicon.ico` on every load and get a `404`. A `data:` URL is not an outside resource (TRK-27), so nothing is loaded and the Network tab stays clean for V-01.

## Testing Approach

### Automated (pytest, `tests/test_page.py`)

| Test | What it checks |
|---|---|
| `test_trk25_root_serves_html_page` | `GET /` returns `200`, the content type starts with `text/html`, and the body contains every id from the [Element IDs](#element-ids) list. |
| `test_trk26_api_schema_unchanged` | The set of paths in `app.openapi()` is exactly the API's existing paths, written out by hand in the test: `/restaurants`, `/restaurants/{restaurant_id}/menu`, `/orders`, `/orders/{order_id}`, `/orders/{order_id}/status`, `/orders/{order_id}/tracking`. `"/"` is not among them. This test checks paths only; the "bodies and status codes unchanged" part of TRK-26 is covered by the existing suite still passing unchanged. |
| `test_trk27_page_has_no_absolute_urls` | Reads `index.html` and fails if `"http://"`, `"https://"`, or a protocol-relative `src="//`, `href="//` or CSS `url(//` appears anywhere in it. So `index.html` must not contain one anywhere, including comments, visible instructions, or an SVG `xmlns`. |
| `test_trk47_page_never_writes_html` | Reads `index.html` and fails if `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, or `eval(` appears anywhere in it. |
| `test_trk26_trk27_page_calls_only_existing_api_endpoints` | *(added in Slice 10: page ↔ API contract)* Reads every `api("METHOD", path)` call in the page's script. They must be exactly the four calls in [Endpoints the page calls](#endpoints-the-page-calls-all-existing-all-unchanged) (so never `PATCH`), and each must be a real route with that method in `app.openapi()`. |
| `test_trk28_trk29_trk34_trk35_api_returns_every_field_the_page_reads` | *(added in Slice 10: page ↔ API contract)* Calls the real API and checks that every field the page reads (restaurant, menu item, order, tracking, history entry, error body) is in the response, and that the page's script reads each one. Renaming a field on either side fails this test. |

- Every earlier test still passes. TRK-18 has no single test (tasks.md A6); `routes/pages.py` reads no time, which is confirmed by the diff review for `datetime.now` outside `src/clock.py`.

> **Note:** With these 6 new tests the suite goes from 171 to **177**; that is the number in verification.md's A3 table and Part B, B1.

**What these tests do and do not prove:**

- They prove the page is served, the API's paths did not change, and two source rules hold (no outside resources, no HTML writing).
- They do **NOT** prove the JavaScript behaves correctly. pytest cannot run browser JavaScript, and browser automation was declined. Ruff does not check HTML or JavaScript either, so the script is not linted by any tool.
- This limit is to be stated in the README and in the reflection, not left for the reader to find.

### Manual (`docs/verification.md`, Slice 10 section)

Each check lists the criteria it covers, the exact steps, and the expected result. Each one is recorded with the date, the browser and its version, and pass or fail. All checks are done in one current desktop browser, named in the file. The browser's developer tools **Network** tab is used to see which requests were sent. The app is started as in the README (`.venv\Scripts\python -m uvicorn src.main:app`) unless a check says otherwise.

- **V-01** (TRK-27, TRK-28): Start the app and open `http://127.0.0.1:8000/`. All seeded restaurants are listed with name, cuisine, hours, and prep time, matching `GET /restaurants` in `/docs`. Every request in the Network tab goes to `127.0.0.1:8000`, and there is no request for `/favicon.ico`.
- **V-02** (TRK-29): Pick a restaurant. The menu matches `GET /restaurants/{id}/menu`, prices are in dollars with 2 decimals, and every quantity starts at 0.
- **V-03** (TRK-31): Press Place order with every quantity at 0. The message appears in `form-message` and no `POST /orders` shows in the Network tab.
- **V-04** (TRK-30, TRK-32, TRK-34, TRK-35, TRK-36, TRK-38): Order 2 of one item with an address and no coordinates (Ex: 2 × Tiramisu at Nonna's Kitchen -> `$17.00`). The order id, total, and address appear. `PLACED` is marked reached with a local time to the second. The ETA is the placement time plus prep time plus 9 minutes (TRK-16), in local time, to the minute (Ex: Nonna's Kitchen, 25 min prep -> placement time + 34 min). The request body in the Network tab has no `delivery_lat` or `delivery_lng`.
- **V-05** (TRK-36, TRK-38, TRK-40, TRK-41): With the order from V-04 on screen, run `.venv\Scripts\python -m scripts.simulate_driver ORDER_ID --delay 6` in a second terminal. The delay is longer than the 5 second poll so that every status is seen by at least one poll. Each new status appears on the page within about 5 seconds. The ETA changes at `READY` and `PICKED_UP`; at `PREPARING` it moves by only the simulator's delay (6 s), so to the minute it may look the same. Then `DELIVERED` ends with **Delivered** in place of the ETA and "Tracking ended" in `poll-state`. The Network tab shows no tracking requests after that.
- **V-06** (TRK-32, TRK-45): Fill in only latitude and place an order. The request is sent and `"INVALID_COORDINATES: ..."` appears in `form-message`. No new order summary appears (an earlier order's summary, if any, stays).
- **V-07** (TRK-45): Pick at least one item, leave the address empty, and place an order. The request is sent and `"VALIDATION_ERROR: The request body or parameters are invalid."` appears in `form-message`. No new order summary appears.
- **V-08** (TRK-37, TRK-39, TRK-41): Place an order, then send `PATCH /orders/{id}/status` with `CANCELLED` from `/docs`. Within about 5 seconds the page shows `PLACED` then `CANCELLED` with times, says the order was cancelled, shows **Cancelled** in place of the ETA, and stops polling.
- **V-09** (TRK-42): While an order is being tracked, stop uvicorn. The connection message appears in `poll-state`, the last status stays on screen, and retries show in the Network tab every 5 seconds. Start uvicorn again with the same command. The app keeps `minidash.db` on restart (it only seeds an empty database), so the order still exists and tracking picks back up.
- **V-10** (TRK-33): Turn on network throttling in the developer tools and double-click Place order. Exactly one `POST /orders` is sent, and the button is disabled until the response arrives.
- **V-11** (TRK-44): Place order A. While it is still being tracked, place order B. After B's `201`, the Network tab shows tracking requests for B only, and A's details never come back on screen.
- **V-12** (TRK-47): Place an order with the address `<b>bold</b><img src=x>`. The order summary shows that text exactly as typed, with no bold text and no broken image.
- **V-13** (TRK-43): While an order is being tracked, stop uvicorn and start it against a new, empty database: `$env:MINIDASH_DB = "verify_frontend.db"; .venv\Scripts\python -m uvicorn src.main:app`. The tracked order id does not exist there, so the page shows `"ORDER_NOT_FOUND: ..."` in `tracking-error` and the Network tab shows no further tracking requests. Afterward stop uvicorn and run `Remove-Item Env:MINIDASH_DB`. `verify_frontend.db` is ignored by git (`*.db`) and can be deleted.
- **V-14** (TRK-46): Temporarily change fetch path `"/restaurants"` in `loadRestaurants()` to `"/restaurantz"` and reload the page (a reload, Ex: F5: the browser may otherwise reuse its cached copy of the page, since `GET /` sends no `Cache-Control` header). `"HTTP 404: The request was rejected."` appears in `form-message`. Revert the edit and reload; the restaurants appear again. Then stop uvicorn, pick a restaurant, and `"Could not reach the server."` appears in `form-message`.
- **V-15** (TRK-48): Look at the page. The header is red with white text, the body is white with black text, orange appears only on borders and trims, and error text (Ex: from V-06) is red.

> **Note:** V-09 assumes the app was first started **without** `MINIDASH_DB` set, so restarting "with the same command" reopens the same `minidash.db`. If `MINIDASH_DB` is still set from an earlier check (Ex: V-13), the order will not be found after the restart.

### Mutation checks (for the slice)

- Point `GET /` at a file name that does not exist. `test_trk25_root_serves_html_page` must fail.
- Add one line that sets `innerHTML` in `index.html`. `test_trk47_page_never_writes_html` must fail.
- Remove `include_in_schema=False`. `test_trk26_api_schema_unchanged` must fail.
- Manual: change the polling so it always schedules the next request, even when `poll_after_seconds` is `null`. Re-run V-05. Tracking requests must keep appearing after `DELIVERED`. Then revert and re-run V-05 to confirm it passes again. Record both runs.

## Dependencies

- No new runtime or dev dependencies.
- The page uses only built-in browser features: `fetch`, `setTimeout`, `clearTimeout`, `Date`, `toLocaleTimeString`, `document.createElement`, and `textContent`.
- No `package.json` and no `node_modules`.

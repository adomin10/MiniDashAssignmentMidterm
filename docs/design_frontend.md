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

> **Amendment (2026-10-31, Slice 11):** The page changed at my request (requirements_frontend.md, Amendment): no coordinate boxes, a Section 3 **Order Information** panel with the bill and a rounded total, tracking moved to Section 4 with unreached steps left blank, and an order-number lookup box in the header that calls `GET /orders/{id}`. Parts of this design marked "amended" or new were written by Claude from my instructions. The server and the API are unchanged.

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
        OR[routes/orders.py<br/>POST /orders<br/>GET /orders/id<br/>PATCH /orders/id/status]
        TR[routes/tracking.py<br/>GET /orders/id/tracking]
    end

    FILE[static/index.html]
    REST[(services, repository,<br/>SQLite<br/>all unchanged)]

    Browser -->|1. load page| PG
    PG -->|FileResponse| FILE
    Browser -->|2. restaurants, menu| RR
    Browser -->|3. place order<br/>5. look up order| OR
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
| `GET /orders/{id}` *(new, Slice 11)* | Header lookup: the order's details for **Order Information** | TRK-51 to TRK-53 |

`PATCH /orders/{id}/status` is never called by the page.

#### `POST /orders` body sent by the page

Field names as in the baseline's `OrderCreate` model in `src/models.py`:

```json
{
  "restaurant_id": 2,
  "items": [ { "menu_item_id": 5, "quantity": 2 } ],
  "address": "350 5th Ave, New York, NY"
}
```

- *(amended 2026-10-31, Slice 11)* The page never sends `delivery_lat` or `delivery_lng` (TRK-32): it has no coordinate boxes.
- Every call uses a relative path (Ex: `fetch("/restaurants")`), so the page only ever talks to the origin it was served from (TRK-27).

## Page Layout

*(amended 2026-10-31, Slice 11)*

```
+----------------------------------------------------------------------+
| MiniDash                              Order # [____] [Show]          |
|                                       (prompt, Ex: Order 999 was not |
|                                        found.)                       |
+-------------------------------+--------------------------------------+
| 1. Restaurant                 | 3. Order Information                 |
|  ( ) Lotus Garden  Chinese    |  Restaurant   Casa Verde             |
|      11:00-22:00 · 20 min prep|  Order        #7                     |
|  (•) Casa Verde    Mexican    |  Deliver to   350 5th Ave, New York..|
|      10:00-21:00 · 15 min prep|  3 × Carne Asada Tacos @ $12.95 $38.85|
|  ...                          |  2 × Chicken Burrito   @ $13.50 $27.00|
| 2. Menu                       |  1 × Chips and Guacamole @ $6.99 $6.99|
|  Carne Asada Tacos  $12.95 [3]|  Subtotal                      $72.84|
|  Chicken Burrito    $13.50 [2]|  Total (nearest 5¢)            $72.85|
|  Chips and Guacamole $6.99 [1]|  No tax is applied.                  |
|  Address [_________________]  +--------------------------------------+
|  [ Place order ]              | 4. Tracking Order #7                 |
|                               |  Status: PREPARING                   |
|  (form errors, in red)        |  ETA: 12:29 PM                       |
|                               |  [x] PLACED      12:05:03 PM         |
|                               |  [x] PREPARING   12:05:06 PM         |
|                               |  [ ] READY                           |
|                               |  [ ] PICKED_UP                       |
|                               |  [ ] DELIVERED                       |
|                               |  Updating every 5 s                  |
+-------------------------------+--------------------------------------+
```

> **Note:** The sketch uses the seeded data (`src/seed.py`): Casa Verde (15 min prep), 3 × `$12.95` + 2 × `$13.50` + 1 × `$6.99` = **`$72.84`**, rounded to the nearest 5 cents **`$72.85`**; no coordinates (3.0 km = 9 travel minutes), `PREPARING` at 12:05:06 -> ETA 12:05 + 15 + 9 = **12:29 PM**. Sections 3 and 4 are stacked panels in the right-hand column, both always visible (decided 2026-10-31).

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
| Lookup box and its prompt, in the header *(new, Slice 11)* | White box with black text; the prompt in white, like the header text (red text would not show on the red header) |

> **Note (decided 2026-10-30):** Error text is pure red `#FF0000`; the header is the darker `#C62828`. Measured contrast against white (WCAG 2 formula): `#C62828` is 5.62:1, so the white header text on it meets the usual 4.5:1 minimum for normal text. `#FF0000` is 4.00:1, below that minimum; this is accepted for the error text. Orange is 2.0:1 to 2.7:1 (Ex: `#FF9800` is 2.16:1), which is why it is kept off text.

### Element IDs

These ids are the contract between the page and `tests/test_page.py`. Renaming one means updating this list first.

| Id | Holds | Criteria |
|---|---|---|
| `restaurant-list` | Restaurants panel list | TRK-28 |
| `menu-list` | Menu items with their quantity boxes | TRK-29 |
| `address-input` *(amended 2026-10-31, Slice 11)* | The address input (the `lat-input` and `lng-input` boxes are removed) | TRK-30, TRK-32 |
| `place-order-button` | Place order | TRK-30, TRK-33 |
| `form-message` | Messages and errors from the restaurants, menu, and order requests | TRK-31, TRK-45, TRK-46 |
| `order-restaurant`, `order-number`, `order-address` *(new, Slice 11)* | Order Information: restaurant name, "#N", the recorded address (replace `order-summary`) | TRK-34, TRK-49 |
| `order-items` *(new, Slice 11)* | Order Information: one line per item, "Q × name @ unit price" and the line total | TRK-49 |
| `order-subtotal`, `order-total` *(new, Slice 11)* | Order Information: the server's total, and the total rounded to the nearest 5 cents | TRK-49, TRK-50 |
| `lookup-input`, `lookup-button`, `lookup-message` *(new, Slice 11)* | Header lookup: the box, the **Show** button, and the short prompt | TRK-51 to TRK-53 |
| `tracking-order` | "Order #N" in the tracking heading, Section 4 (added in Slice 10: TRK-35 needs the order id shown, and no id held it) | TRK-35 |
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
| `restaurantNames` *(new, Slice 11)* | `Map` of restaurant id -> name, filled by `loadRestaurants()`, so Order Information can show the restaurant's name (the order responses carry only `restaurant_id`). |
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
| `placeOrder()` *(amended 2026-10-31, Slice 11)* | Builds the body (no coordinates), does the TRK-31 check, disables the button while waiting, sends `POST /orders`, then on `201` calls `showOrder()` and `startTracking()`. | TRK-30 to TRK-34 |
| `showOrder(order)` *(new, Slice 11)* | Fills Order Information from an order response (`POST /orders` or `GET /orders/{id}`): name from `restaurantNames` (or "Restaurant #id" if unknown), "#id", the address, one line per item from the server's `quantity`, `name`, `unit_price_cents`, `line_total_cents`, the subtotal from `total_cents`, and the rounded total. | TRK-49, TRK-50 |
| `roundToNearest5(cents)` -> number *(new, Slice 11)* | `Math.round(cents / 5) * 5`. With whole cents, `cents / 5` is never exactly halfway, so remainders 1-2 round down and 3-4 round up. Ex: `7284` -> `7285`, `2097` -> `2095`. The page's only arithmetic on money. | TRK-50 |
| `lookupOrder()` *(new, Slice 11)* | Reads `lookup-input`. Empty or not a whole number of 1 or more: a prompt in `lookup-message`, no request. Else `GET /orders/{id}`: on `200`, clear the prompt, `showOrder()` and `startTracking()`; on `404` or `422`, "Order N was not found." and nothing else changes; any other failure, `describeError()` in the prompt. | TRK-51 to TRK-53 |
| `startTracking(orderId)` | Clears any pending `pollTimer`, sets `activeOrderId`, clears the tracking panel, and calls `pollOnce(orderId)` right away. | TRK-35, TRK-44 |
| `pollOnce(orderId)` | One `GET /orders/{id}/tracking`, then decides what happens next (see [Polling Rules](#polling-rules)). | TRK-40 to TRK-44 |
| `renderTracking(data)` *(amended 2026-10-31, Slice 11)* | Fills `tracking-status`, `tracking-eta`, and `tracking-history`. A step not reached yet is `[ ]` and its name, with nothing after it. | TRK-36 to TRK-39 |
| `formatTime(iso, withSeconds)` -> string | `new Date(iso)` shown with `toLocaleTimeString` in local time. The fraction of a second is first cut to 3 digits (`iso.replace(/(\.\d{3})\d+/, "$1")`): the running app's timestamps have 6 (Ex: `…T02:35:45.295354Z`), and the JavaScript date format only defines 3. | TRK-38 |
| `formatDollars(cents)` -> string | `"$" + (cents / 100).toFixed(2)`. | TRK-29, TRK-49, TRK-50 |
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
    Idle --> Requesting: order placed (201) or looked up (200)
    Requesting --> Waiting: 200, poll_after_seconds is a number
    Waiting --> Requesting: timer fires
    Requesting --> Ended: 200, poll_after_seconds is null
    Requesting --> Retrying: network failure
    Retrying --> Requesting: timer fires (last interval)
    Requesting --> Stopped: error response
    Waiting --> Requesting: new order placed or looked up (old timer cleared)
    Retrying --> Requesting: new order placed or looked up (old timer cleared)
    Ended --> Requesting: new order placed or looked up
    Stopped --> Requesting: new order placed or looked up
```

> **Note:** *(amended 2026-10-31, Slice 11)* A lookup (TRK-51) starts tracking exactly like a placed order: `GET /orders/{id}` takes the place of `POST /orders` in the sequence diagram above, and the polling loop is the same. A failed lookup changes nothing, so the state does not move.

> **Note:** A new order can also be placed while a request is in the Requesting state. The old request is not cancelled; its response is thrown away by the `activeOrderId` check in [Polling Rules](#polling-rules).

## Display Rules

- History times are shown with seconds (Ex: 12:05:03 PM). With the simulator's short delay, several steps happen in the same minute, and minutes alone would make them look identical.
- The ETA is shown to the minute (Ex: 12:41 PM), since it is an estimate. Seconds are dropped, not rounded.
- Restaurant opening hours are shown exactly as the API returns them. They are restaurant hours, not UTC timestamps, so they are not converted.
- Prices and totals come from integer cents and are only divided by 100 for display. The page never adds up prices: item line totals and the subtotal are the server's. *(amended 2026-10-31, Slice 11)* The one calculation is the rounded total (TRK-50), `roundToNearest5(total_cents)`, shown under the subtotal and never sent anywhere.
- *(new, Slice 11)* A step not reached yet shows `[ ]` and its name with blank space after it, where a reached step shows its time (TRK-36).
- *(new, Slice 11)* The lookup box accepts digits only after trimming spaces (`/^[0-9]+$/`) and a value of 1 or more; anything else gets a prompt and no request (TRK-52).
- A quantity box whose value is not a whole number of 1 or more is treated as 0 and left out of the order (TRK-30, TRK-31). The check is `Number.isInteger(Number(box.value))` and 1 or more, never `parseInt`, which would turn `"2.5"` into `2`.

## Error Handling

- All requests go through `api()`, which never throws, so one failed request can't stop the rest of the page from working.
- Restaurant, menu, and order form errors go in `form-message`. Tracking errors go in `tracking-error`. *(amended 2026-10-31, Slice 11)* Lookup prompts and lookup errors go in `lookup-message`. Each is cleared the next time its own kind of request succeeds.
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
- ~~**No "track an order by id" box.** Declined. The demo flows from placing an order on the page.~~ **Reversed 2026-10-31 (Slice 11):** a small lookup box in the header (TRK-51 to TRK-53).
- **No coordinate boxes** *(Slice 11)*. Customers rarely know their exact latitude and longitude; every order from the page uses the 3.0 km default (TRK-32).
- **`textContent` only, never `innerHTML`,** for anything from the API or the customer (TRK-47). Data from the database or a typed address can't turn into markup.
- **The page shows what the server says and does not repeat the server's rules.** ETA, pricing, coordinate checks, address checks, and the status flow each live in one place, the server, so the page can't drift out of step with them. The rounded total (TRK-50) is the one display-only calculation on the page; the server's exact total is shown next to it.
- **`GET /` is left out of the API schema** so `/docs` stays a clean picture of the API.
- **An empty inline icon** (`<link rel="icon" href="data:,">` in `index.html`, decided 2026-10-30). Without it, browsers ask for `/favicon.ico` on every load and get a `404`. A `data:` URL is not an outside resource (TRK-27), so nothing is loaded and the Network tab stays clean for V-01.

## Testing Approach

### Automated (pytest, `tests/test_page.py`)

| Test | What it checks |
|---|---|
| `test_trk25_root_serves_html_page` | `GET /` returns `200`, the content type starts with `text/html`, and the body contains every id from the [Element IDs](#element-ids) list. |
| `test_trk32_page_never_sends_coordinates` *(new, Slice 11)* | Reads `index.html` and fails if `delivery_lat`, `delivery_lng`, `lat-input` or `lng-input` appears anywhere in it. |
| `test_trk26_api_schema_unchanged` | The set of paths in `app.openapi()` is exactly the API's existing paths, written out by hand in the test: `/restaurants`, `/restaurants/{restaurant_id}/menu`, `/orders`, `/orders/{order_id}`, `/orders/{order_id}/status`, `/orders/{order_id}/tracking`. `"/"` is not among them. This test checks paths only; the "bodies and status codes unchanged" part of TRK-26 is covered by the existing suite still passing unchanged. |
| `test_trk27_page_has_no_absolute_urls` | Reads `index.html` and fails if `"http://"`, `"https://"`, or a protocol-relative `src="//`, `href="//` or CSS `url(//` appears anywhere in it. So `index.html` must not contain one anywhere, including comments, visible instructions, or an SVG `xmlns`. |
| `test_trk47_page_never_writes_html` | Reads `index.html` and fails if `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, or `eval(` appears anywhere in it. |
| `test_trk26_trk27_trk51_page_calls_only_existing_api_endpoints` | *(added in Slice 10: page ↔ API contract)* Reads every `api("METHOD", path)` call in the page's script. They must be exactly the five calls in [Endpoints the page calls](#endpoints-the-page-calls-all-existing-all-unchanged) (so never `PATCH`; *(amended 2026-10-31, Slice 11)* four in Slice 10, plus `GET /orders/{id}`), and each must be a real route with that method in `app.openapi()`. |
| `test_trk28_trk29_trk34_trk35_trk49_api_returns_every_field_the_page_reads` | *(added in Slice 10: page ↔ API contract)* Calls the real API and checks that every field the page reads (restaurant, menu item, placed order, looked-up order, order item, tracking, history entry, error body; *(amended 2026-10-31, Slice 11)* order items and `restaurant_id` added) is in the response, and that the page's script reads each one. Renaming a field on either side fails this test. |

- Every earlier test still passes. TRK-18 has no single test (tasks.md A6); `routes/pages.py` reads no time, which is confirmed by the diff review for `datetime.now` outside `src/clock.py`.

> **Note:** Slice 10 added 6 tests (171 -> 177); Slice 11 adds `test_trk32_page_never_sends_coordinates` (**178**). Those are the numbers in verification.md's A3 table and Part B, B1.

**What these tests do and do not prove:**

- They prove the page is served, the API's paths did not change, and two source rules hold (no outside resources, no HTML writing).
- They do **NOT** prove the JavaScript behaves correctly. pytest cannot run browser JavaScript, and browser automation was declined. Ruff does not check HTML or JavaScript either, so the script is not linted by any tool.
- This limit is to be stated in the README and in the reflection, not left for the reader to find.

### Manual (`docs/verification.md`, Slice 10 section)

Each check lists the criteria it covers, the exact steps, and the expected result. Each one is recorded with the date, the browser and its version, and pass or fail. All checks are done in one current desktop browser, named in the file. The browser's developer tools **Network** tab is used to see which requests were sent. The app is started as in the README (`.venv\Scripts\python -m uvicorn src.main:app`) unless a check says otherwise.

- **V-01** (TRK-27, TRK-28): Start the app and open `http://127.0.0.1:8000/`. All seeded restaurants are listed with name, cuisine, hours, and prep time, matching `GET /restaurants` in `/docs`. Every request in the Network tab goes to `127.0.0.1:8000`, and there is no request for `/favicon.ico`.
- **V-02** (TRK-29): Pick a restaurant. The menu matches `GET /restaurants/{id}/menu`, prices are in dollars with 2 decimals, and every quantity starts at 0.
- **V-03** (TRK-31): Press Place order with every quantity at 0. The message appears in `form-message` and no `POST /orders` shows in the Network tab.
- **V-04** (TRK-30, TRK-32, TRK-34, TRK-35, TRK-36, TRK-38, TRK-49) *(amended 2026-10-31, Slice 11)*: Order 2 of one item with an address (Ex: 2 × Tiramisu at Nonna's Kitchen -> `$17.00`); there are no coordinate boxes. Order Information shows Nonna's Kitchen, the order number, the address, "2 × Tiramisu @ $8.50" with `$17.00`, subtotal `$17.00`, total `$17.00`. The four steps not reached yet show no text. `PLACED` is marked reached with a local time to the second. The ETA is the placement time plus prep time plus 9 minutes (TRK-16), in local time, to the minute (Ex: Nonna's Kitchen, 25 min prep -> placement time + 34 min). The request body in the Network tab has no `delivery_lat` or `delivery_lng`.
- **V-05** (TRK-36, TRK-38, TRK-40, TRK-41): With the order from V-04 on screen, run `.venv\Scripts\python -m scripts.simulate_driver ORDER_ID --delay 6` in a second terminal. The delay is longer than the 5 second poll so that every status is seen by at least one poll. Each new status appears on the page within about 5 seconds. The ETA changes at `READY` and `PICKED_UP`; at `PREPARING` it moves by only the simulator's delay (6 s), so to the minute it may look the same. Then `DELIVERED` ends with **Delivered** in place of the ETA and "Tracking ended" in `poll-state`. The Network tab shows no tracking requests after that.
- **V-06** (TRK-30, TRK-45) *(amended 2026-10-31, Slice 11)*: Set one quantity to `101` and place an order. The request is sent and `"VALIDATION_ERROR: The request body or parameters are invalid."` appears in `form-message`. Order Information does not change. (Before Slice 11 this check used a half coordinate pair, which the page can no longer send.)
- **V-07** (TRK-45): Pick at least one item, leave the address empty, and place an order. The request is sent and `"VALIDATION_ERROR: The request body or parameters are invalid."` appears in `form-message`. Order Information does not change.
- **V-08** (TRK-37, TRK-39, TRK-41): Place an order, then send `PATCH /orders/{id}/status` with `CANCELLED` from `/docs`. Within about 5 seconds the page shows `PLACED` then `CANCELLED` with times, says the order was cancelled, shows **Cancelled** in place of the ETA, and stops polling.
- **V-09** (TRK-42): While an order is being tracked, stop uvicorn. The connection message appears in `poll-state`, the last status stays on screen, and retries show in the Network tab every 5 seconds. Start uvicorn again with the same command. The app keeps `minidash.db` on restart (it only seeds an empty database), so the order still exists and tracking picks back up.
- **V-10** (TRK-33): Turn on network throttling in the developer tools and double-click Place order. Exactly one `POST /orders` is sent, and the button is disabled until the response arrives.
- **V-11** (TRK-44): Place order A. While it is still being tracked, place order B. After B's `201`, the Network tab shows tracking requests for B only, and A's details never come back on screen.
- **V-12** (TRK-47): Place an order with the address `<b>bold</b><img src=x>`. *(amended 2026-10-31, Slice 11)* Order Information shows that text as the address exactly as typed, with no bold text and no broken image.
- **V-13** (TRK-43): While an order is being tracked, stop uvicorn and start it against a new, empty database: `$env:MINIDASH_DB = "verify_frontend.db"; .venv\Scripts\python -m uvicorn src.main:app`. The tracked order id does not exist there, so the page shows `"ORDER_NOT_FOUND: ..."` in `tracking-error` and the Network tab shows no further tracking requests. Afterward stop uvicorn and run `Remove-Item Env:MINIDASH_DB`. `verify_frontend.db` is ignored by git (`*.db`) and can be deleted.
- **V-14** (TRK-46): Temporarily change fetch path `"/restaurants"` in `loadRestaurants()` to `"/restaurantz"` and reload the page (a reload, Ex: F5: the browser may otherwise reuse its cached copy of the page, since `GET /` sends no `Cache-Control` header). `"HTTP 404: The request was rejected."` appears in `form-message`. Revert the edit and reload; the restaurants appear again. Then stop uvicorn, pick a restaurant, and `"Could not reach the server."` appears in `form-message`.
- **V-15** (TRK-48): Look at the page. The header is red with white text, the body is white with black text, orange appears only on borders and trims, and error text (Ex: from V-06) is red. *(amended 2026-10-31, Slice 11)* The lookup prompt in the header is white.
- **V-16** (TRK-49, TRK-50) *(new, Slice 11)*: At Casa Verde, order 3 × Carne Asada Tacos, 2 × Chicken Burrito and 1 × Chips and Guacamole. Order Information shows Casa Verde, the order number, the address, the three lines (`$38.85`, `$27.00`, `$6.99`), subtotal **`$72.84`**, total **`$72.85`**, and no tax.
- **V-17** (TRK-50) *(new, Slice 11)*: Order 3 × Chips and Guacamole. Subtotal **`$20.97`**, total **`$20.95`** (rounded down). Then 1 × Carne Asada Tacos: subtotal and total both **`$12.95`**.
- **V-18** (TRK-51, TRK-44) *(new, Slice 11)*: With an order tracked, type the number of an earlier order into the lookup box and press **Show** (or Enter). Sections 3 and 4 switch to that order, a `GET /orders/{id}` and its tracking requests appear in the Network tab, and no more tracking requests go to the order shown before.
- **V-19** (TRK-52) *(new, Slice 11)*: Submit the lookup box empty, then with `abc`, `0` and `2.5`. Each time a short prompt appears next to the box, no request appears in the Network tab, and nothing else on the page changes.
- **V-20** (TRK-53) *(new, Slice 11)*: Look up `999` (no such order). The prompt says "Order 999 was not found."; Sections 3 and 4 still show, and keep tracking, the order shown before.

> **Note:** V-09 assumes the app was first started **without** `MINIDASH_DB` set, so restarting "with the same command" reopens the same `minidash.db`. If `MINIDASH_DB` is still set from an earlier check (Ex: V-13), the order will not be found after the restart.

### Mutation checks (for the slice)

- Point `GET /` at a file name that does not exist. `test_trk25_root_serves_html_page` must fail.
- Add one line that sets `innerHTML` in `index.html`. `test_trk47_page_never_writes_html` must fail.
- Remove `include_in_schema=False`. `test_trk26_api_schema_unchanged` must fail.
- *(new, Slice 11)* Add `delivery_lat: 0,` to the order body in `placeOrder()`. `test_trk32_page_never_sends_coordinates` must fail.
- *(new, Slice 11)* Manual: change `Math.round` to `Math.floor` in `roundToNearest5()`. Re-run V-16: the total shows `$72.80` instead of `$72.85`. Then revert and re-run V-16.
- Manual: change the polling so it always schedules the next request, even when `poll_after_seconds` is `null`. Re-run V-05. Tracking requests must keep appearing after `DELIVERED`. Then revert and re-run V-05 to confirm it passes again. Record both runs.

## Dependencies

- No new runtime or dev dependencies.
- The page uses only built-in browser features: `fetch`, `setTimeout`, `clearTimeout`, `Date`, `toLocaleTimeString`, `document.createElement`, and `textContent`.
- No `package.json` and no `node_modules`.

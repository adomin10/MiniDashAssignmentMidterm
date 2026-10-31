# MiniDash - Track C: Live Order Tracking

## tasks.md

## Overview

- This is the ordered build plan for Live Order Tracking. Each slice is one small, reviewable change: one commit, one `AI_LOG.md` entry, and the tests that verify it.
- The source of truth is [requirements.md](requirements.md) (criteria `TRK-01` … `TRK-24`) and [design.md](design.md), together with the assignment PDF.
- Every test name starts with the criterion ID it verifies (Ex: `test_trk03_skipped_status_is_rejected`).
- Every slice ends with:
  - the full suite: `.venv\Scripts\python -m pytest`
  - the linter and formatter: `ruff check .` and `ruff format --check .`
  - a quick app smoke run
  - a **mutation check**: break the rule on purpose and confirm at least one test fails, then restore it
  - a review of the whole diff for anything outside the slice
- The README's endpoint and error tables are updated in the slice that changes them.

> **Drafting note:** Claude (Claude Code, Claude Opus 5.5) drafted this plan from my `requirements.md` and `design.md`. See `AI_LOG.md`.

### Assumptions (not blocking; correct any you disagree with)

- **A1:** `NaN` or `Infinity` in `delivery_lat` / `delivery_lng` (Python's JSON parser accepts them) are outside the allowed range, so they get `INVALID_COORDINATES` (TRK-20).
- **A2:** TRK-07 (race) is tested by having the service read a stale order (monkeypatched repository read), as design.md says: "calling the service with a stale expected status directly".
- **A3:** TRK-08 (one transaction) is tested by forcing the history insert to fail after the status update and checking that status, history, and ETA are all unchanged.
- **A4:** The simulator takes its HTTP call and its `sleep` as arguments so tests can run it against `TestClient` with no real waiting (CLAUDE.md: no real sleeps in tests). The command-line entry point passes `urllib` and `time.sleep`.
- **A5:** If the simulator cannot reach the API at all, it prints the error and exits non-zero, the same as TRK-22.
- **A6:** TRK-18 has no single test. It is proven by the exact-timestamp assertions in Slices 4, 6, 7, and 8, which would fail if any code read the real time, and by a diff review for `datetime.now` outside `src/clock.py`.

## Traceability

| Criterion | Slice(s) | Test file(s) |
|---|---|---|
| TRK-01 | 4 | `test_tracking_placement.py` |
| TRK-02 | 6 | `test_status_transitions.py` |
| TRK-03 | 1, 6, 7 | `test_status_flow.py`, `test_status_transitions.py`, `test_eta_updates.py` |
| TRK-04 | 1, 6 | `test_status_flow.py`, `test_status_transitions.py` |
| TRK-05 | 1, 6 | `test_status_flow.py`, `test_status_transitions.py` |
| TRK-06 | 6, 8 | `test_status_transitions.py`, `test_tracking_endpoint.py` |
| TRK-07 | 6 | `test_status_transitions.py` |
| TRK-08 | 6, 7 | `test_status_transitions.py`, `test_eta_updates.py` |
| TRK-09 | 8 | `test_tracking_endpoint.py` |
| TRK-10 | 8 | `test_tracking_endpoint.py` |
| TRK-11 | 8 | `test_tracking_endpoint.py` |
| TRK-12 | 8 | `test_tracking_endpoint.py` |
| TRK-13 | 2, 4, 7 | `test_eta.py`, `test_tracking_placement.py`, `test_eta_updates.py` |
| TRK-14 | 2 | `test_eta.py` |
| TRK-15 | 2, 5 | `test_eta.py`, `test_order_coordinates.py` |
| TRK-16 | 2, 4 | `test_eta.py`, `test_tracking_placement.py` |
| TRK-17 | 2, 7 | `test_eta.py`, `test_eta_updates.py` |
| TRK-18 | 4, 6, 7, 8 | exact-timestamp assertions (see A6), plus `test_tracking_placement.py` (one clock read) |
| TRK-20 | 5 | `test_order_coordinates.py` |
| TRK-21 | 9 | `test_simulate_driver.py` |
| TRK-22 | 9 | `test_simulate_driver.py` |
| TRK-23 | 9 | `test_simulate_driver.py` |
| TRK-24 | 9 | `test_simulate_driver.py` |
| TRK-25 | 10 | `test_page.py` |
| TRK-26 | 10 | `test_page.py` (+ the whole existing suite, unchanged) |
| TRK-27 | 10 | `test_page.py`; manual V-01 |
| TRK-28 | 10 | `test_page.py` (page ↔ API fields); manual V-01 |
| TRK-29 | 10 | `test_page.py` (page ↔ API fields); manual V-02 |
| TRK-30 | 10 | manual V-04 |
| TRK-31 | 10 | manual V-03 |
| TRK-32 | 10, 11 | `test_page.py` (`test_trk32_page_never_sends_coordinates`, Slice 11); manual V-04 |
| TRK-33 | 10 | manual V-10 |
| TRK-34 | 10, 11 | `test_page.py` (page ↔ API fields); manual V-04, V-16 |
| TRK-35 | 10 | `test_page.py` (page ↔ API fields); manual V-04 |
| TRK-36 | 10, 11 | manual V-04, V-05 |
| TRK-37 | 10 | manual V-08 |
| TRK-38 | 10 | manual V-04, V-05 |
| TRK-39 | 10 | manual V-05, V-08 |
| TRK-40 | 10 | manual V-05 |
| TRK-41 | 10 | manual V-05, V-08 |
| TRK-42 | 10 | manual V-09 |
| TRK-43 | 10 | manual V-13 |
| TRK-44 | 10, 11 | manual V-11, V-18 |
| TRK-45 | 10, 11 | manual V-06, V-07 |
| TRK-46 | 10 | manual V-14 |
| TRK-47 | 10 | `test_page.py`; manual V-12 |
| TRK-48 | 10 | manual V-15 |
| TRK-49 | 11 | `test_page.py` (page ↔ API fields); manual V-04, V-16 |
| TRK-50 | 11 | manual V-16, V-17 |
| TRK-51 | 11 | `test_page.py` (page ↔ API calls); manual V-18 |
| TRK-52 | 11 | manual V-19 |
| TRK-53 | 11 | manual V-20 |

> **Note:** TRK-25 to TRK-53 are the front-end page ([requirements_frontend.md](requirements_frontend.md)). Checks named V-xx are the manual steps in [verification.md](verification.md), Slice 10; pytest cannot run the page's JavaScript.

## Slices

### Slice 1: Status flow rules (pure domain)

- **Goal:** The transition table and its checks, with no database and no HTTP.
- **Criteria:** TRK-03, TRK-04, TRK-05 (rule level).
- **Files:**
  - NEW `src/tracking/__init__.py`, `src/tracking/status_flow.py`: `ALLOWED_TRANSITIONS`, `TERMINAL`, `parse_status()`, `validate_transition(order_id, current, target)`, `next_status()`. Uses the baseline `OrderStatus` from `src/models.py`.
  - MODIFIED `src/errors.py`: add `ConflictError(AppError)` (D2). `parse_status` raises the baseline `InvalidRequestError("UNKNOWN_STATUS")`.
  - NEW `tests/test_status_flow.py`.
- **Tests** (assert on the error class and its `.code`):
  - `test_trk03_only_listed_transitions_are_allowed`: table of all **36** from / to pairs, with the expected result written out by hand.
  - `test_trk04_cancel_after_preparing_is_cancel_not_allowed`: `PREPARING`, `READY`, `PICKED_UP` → `CANCELLED`.
  - `test_trk03_cancel_from_terminal_is_invalid_transition`: `DELIVERED` / `CANCELLED` → `CANCELLED`.
  - `test_trk05_unknown_status_is_rejected`: `"SHIPPED"`, `"placed"`, `""`, `" PLACED"`.
  - `test_next_status_steps_forward_and_stops_at_terminal`.
- **Mutation check:** add `READY` to `PLACED`'s allowed set; at least one test must fail.
- **Done when:** all 36 pairs are covered and the full suite, ruff, and the mutation check pass. No HTTP behavior has changed.

### Slice 2: ETA math (pure domain)

- **Goal:** Distance, travel time, and ETA per status as pure functions.
- **Criteria:** TRK-13 (rule level), TRK-14, TRK-15, TRK-16, TRK-17 (rule level).
- **Files:** NEW `src/tracking/eta.py`, `tests/test_eta.py`.
- **Tests:**
  - `test_trk14_travel_minutes_boundaries`: 0 → 0, 3.00 → 9, 3.01 → 10, 4.00 → 12, plus a value that floating-point noise would push over a whole minute without the rounding.
  - `test_trk15_haversine_known_values`: (0,0)→(0,0) = 0.0; (0,0)→(1,0) = 111.19.
  - `test_trk16_missing_coordinates_use_default_distance`: 3.0 km.
  - `test_trk13_eta_per_status`: `PLACED`, `PREPARING`, `READY`, `PICKED_UP` with hand-computed times.
  - `test_trk17_terminal_status_has_no_eta`.
- **Mutation check:** change `MINUTES_PER_KM` to 2, and separately remove the `round(…, 2)`; a test must fail each time.
- **Done when:** the expected values are hard-coded (never computed by calling `eta.py`) and the full suite and ruff pass.

### Slice 3: Schema and seed data

- **Goal:** Add the tracking tables and restaurant locations without changing any existing `CREATE TABLE` (D6).
- **Criteria:** none directly. This is the data needed by TRK-01, TRK-08, TRK-13, and TRK-15.
- **Files:**
  - MODIFIED `src/schema.sql`: append `restaurant_locations`, `order_tracking`, `order_status_history`, and `idx_status_history_order` at the end. All use `IF NOT EXISTS`; the existing statements are untouched.
  - MODIFIED `src/seed.py`: `RESTAURANT_LOCATIONS` (Manhattan coordinates for the 5 fictional restaurants), inserted by `seed()` with the restaurants.
  - NEW `tests/test_schema.py`.
  - (`src/repository/restaurants.py` selects named columns, so nothing new can leak into restaurant responses.)
- **Tests:**
  - `test_history_rejects_unknown_status`: the `CHECK` constraint raises `IntegrityError`.
  - `test_every_seeded_restaurant_has_a_location_in_range`.
  - `test_init_db_runs_twice_without_error`: idempotent schema and seeding (no duplicate locations).
  - The baseline restaurant tests pass unchanged.
- **Mutation check:** remove the `CHECK` on `order_status_history.status`, and separately drop one restaurant from `RESTAURANT_LOCATIONS`; a test must fail each time.
- **Ask first:** the schema change (CLAUDE.md).
- **Done when:** a fresh DB builds and seeds with the new tables, and all baseline tests pass.

### Slice 4: Tracking starts when an order is placed

- **Goal:** Placing an order writes the `PLACED` history entry and the first ETA in the same transaction. Orders show `estimated_arrival_at`.
- **Criteria:** TRK-01, TRK-13 (at placement), TRK-16, TRK-18.
- **Files:**
  - NEW `src/repository/tracking.py` (`get_restaurant_for_eta`, `insert_tracking`, `add_history`).
  - NEW `src/services/tracking.py` (`start_tracking(conn, order_id, restaurant_id, placed_at, delivery_lat, delivery_lng)`; this slice always passes `None` coordinates).
  - MODIFIED `src/services/orders.py` (`place_order` calls `start_tracking` inside its `with conn:`, with a single clock read for `created_at` and history).
  - MODIFIED `src/repository/orders.py` (`get_order` reads `estimated_arrival_at` by joining `order_tracking`).
  - MODIFIED `src/models.py` (`Order.estimated_arrival_at: datetime | None`, so it serializes like `created_at`, D4).
  - MODIFIED `tests/test_orders.py` (`EXPECTED_ORDER` gains the field).
  - NEW `tests/test_tracking_placement.py`.
  - README.
- **Tests:**
  - `test_trk01_new_order_has_one_placed_history_entry`: exactly one row, `changed_at` equal to the fixed clock.
  - `test_trk13_trk16_new_order_eta_uses_default_distance`: restaurant 1 (prep 20) + 9 → `"2026-10-30T12:29:00Z"`.
  - `test_trk01_failed_order_writes_no_history`: unknown restaurant → 0 rows in `order_tracking` and in history.
- **Mutation check:** skip the `start_tracking` call, or use `avg_prep_minutes` + 0 travel; a test must fail.
- **Done when:** `POST` and `GET /orders/{id}` return `estimated_arrival_at`, and the full suite passes.

### Slice 5: Delivery coordinates on POST /orders

- **Goal:** Optional `delivery_lat` / `delivery_lng`, validated, stored, and used for the distance.
- **Criteria:** TRK-15 (end to end), TRK-20.
- **Files:**
  - MODIFIED `src/models.py` (`OrderCreate` optional fields).
  - MODIFIED `src/services/orders.py` (coordinate check → `InvalidRequestError("INVALID_COORDINATES")`, then pass the coordinates to `start_tracking`, which stores them in `order_tracking`).
  - NEW `tests/test_order_coordinates.py`.
  - README.
- **Tests:**
  - `test_trk20_half_pair_is_rejected_and_stores_nothing`: only lat; only lng.
  - `test_trk20_range_boundaries`: ±90 / ±180 accepted; 90.000001, −180.000001, `NaN` rejected (A1). Assert the row counts of `orders`, `order_tracking`, and history are unchanged.
  - `test_trk15_coordinates_change_the_eta`: delivery at the restaurant's own coordinates → travel 0 → ETA `"2026-10-30T12:20:00Z"`; plus one point whose distance was computed by hand.
- **Mutation check:** change `> 90` to `> 91`; a test must fail.
- **Done when:** bad coordinates return 422 `INVALID_COORDINATES` and write nothing, and the full suite passes.

### Slice 6: Enforce transitions on PATCH /orders/{id}/status, with history

- **Goal:** PATCH goes through the status flow. Valid changes update the status and append history in one transaction. Invalid ones change nothing.
- **Criteria:** TRK-02, TRK-03, TRK-04, TRK-05, TRK-06 (PATCH), TRK-07, TRK-08 (status + history).
- **Files:**
  - MODIFIED `src/models.py` (`StatusUpdate.status: str`).
  - MODIFIED `src/routes/orders.py` (takes `AppClock`; calls `tracking.change_status(conn, clock, order_id, body.status)`, then returns `orders_service.get_order(conn, order_id)`).
  - MODIFIED `src/services/tracking.py` (`change_status`: parse → load → validate → conditional update + history).
  - MODIFIED `src/repository/tracking.py` (`get_order_for_tracking`, `update_status_if`).
  - MODIFIED `src/routes/error_handlers.py` (`ConflictError` → 409).
  - REMOVED the baseline `services/orders.update_status` and `repository/orders.update_status` (replaced; no dead code).
  - MODIFIED `tests/test_orders.py` (unknown status now `UNKNOWN_STATUS`).
  - NEW `tests/test_status_transitions.py`.
  - README.
- **Tests:**
  - `test_trk02_each_allowed_transition_appends_history`: all 5 allowed moves, with fixed-clock timestamps.
  - `test_trk03_invalid_transitions_change_nothing`: same status, skip, backwards, out of terminal. Status, history, and ETA are read before and after and compared.
  - `test_trk04_cancel_after_preparing_returns_409_with_customer_message`: the message names the current status.
  - `test_trk05_unknown_status_is_422_and_checked_before_order_lookup`: unknown status on a missing order → 422, not 404.
  - `test_trk06_patch_unknown_order_is_404`.
  - `test_trk07_stale_read_loses_the_race` (A2).
  - `test_trk08_failed_history_write_rolls_back_status` (A3).
- **Mutation check:** drop `AND status = ?` from `update_status_if` (TRK-07 test must fail), and separately add `READY` to `PLACED`'s set.
- **Ask first:** this changes the existing PATCH contract, as planned in design.md.
- **Done when:** every invalid case is a 4xx and leaves the DB unchanged, and the full suite passes.

### Slice 7: ETA recomputed on every status change

- **Goal:** Each applied transition stores a new ETA in the same transaction. Terminal statuses clear it.
- **Criteria:** TRK-08 (with ETA), TRK-13, TRK-17.
- **Files:**
  - MODIFIED `src/services/tracking.py` (`compute_eta` inside `change_status`).
  - MODIFIED `src/repository/tracking.py` (`update_status_if` also updates `order_tracking.estimated_arrival_at` when the status update hit 1 row).
  - NEW `tests/test_eta_updates.py`.
- **Tests:**
  - `test_trk13_worked_example`: the design.md worked example, exactly. Prep 20, 4.00 km; the clock moves 12:00 → 12:05 → 12:25 → 12:31 → 12:44; the ETAs expected are 12:32, 12:37, 12:42, 12:43, then null. The test uses its own movable clock passed to `create_app`.
  - `test_trk17_cancel_clears_eta`.
  - `test_trk03_rejected_change_keeps_stored_eta`.
  - `test_trk08_failed_history_write_keeps_eta`.
- **Mutation check:** change `PICKUP_WAIT_MINUTES` to 0, or stop clearing the ETA on `DELIVERED`; a test must fail.
- **Done when:** the worked example passes unchanged and the full suite passes.

### Slice 8: GET /orders/{id}/tracking with polling hint

- **Goal:** The customer-facing tracking endpoint.
- **Criteria:** TRK-06 (tracking), TRK-09, TRK-10, TRK-11, TRK-12, TRK-18.
- **Files:**
  - NEW `src/routes/tracking.py`.
  - MODIFIED `src/app.py` (include the router).
  - MODIFIED `src/services/tracking.py` (`get_tracking(conn, order_id)`, `POLL_AFTER_SECONDS = 5`).
  - MODIFIED `src/repository/tracking.py` (`list_history`, ordered by `changed_at, id`).
  - MODIFIED `src/models.py` (`Tracking`, `HistoryEntry`; timestamps typed `datetime`, so they look like `"2026-10-30T12:00:00Z"`, D4).
  - NEW `tests/test_tracking_endpoint.py`.
  - README.
- **Tests:**
  - `test_trk09_tracking_returns_full_shape`: the full JSON is hard-coded.
  - `test_trk10_history_oldest_first_and_same_timestamp_in_insert_order`: several changes at one fixed clock time.
  - `test_trk11_active_order_polls_every_5_seconds`: each non-terminal status.
  - `test_trk12_terminal_order_stops_polling`: `DELIVERED` and `CANCELLED`.
  - `test_trk06_tracking_unknown_order_is_404`.
- **Mutation check:** order history by `id DESC`, or return 5 for terminal orders; a test must fail.
- **Done when:** the endpoint is listed in the README and the full suite passes.

### Slice 9: Driver simulator script

- **Goal:** A script that advances an order to `DELIVERED` over HTTP.
- **Criteria:** TRK-21, TRK-22, TRK-23, TRK-24.
- **Files:**
  - NEW `scripts/simulate_driver.py`: `argparse` (`order_id`, `--delay`, `--base-url`); `urllib.request` + `json`; uses `next_status()`; `send` and `sleep` are injectable (A4).
  - NEW `tests/test_simulate_driver.py`.
  - README (how to run it in the demo).
- **Tests:**
  - `test_trk21_advances_placed_order_to_delivered`: with a `TestClient`-backed `send` and a fake `sleep`, check the printed statuses and ETAs and that the delay is recorded before every step.
  - `test_trk22_api_error_stops_with_nonzero_exit`: the order is moved by someone else mid-run → 409 → error code printed, exit ≠ 0, no further calls.
  - `test_trk23_terminal_order_sends_nothing`: `DELIVERED` and `CANCELLED` → exit 0 and zero PATCH calls.
  - `test_trk24_never_sends_cancelled`: every PATCH body sent is checked.
- **Mutation check:** make the loop skip the delay, or exit 0 on error; a test must fail.
- **Done when:** a live run against uvicorn (`python -m scripts.simulate_driver <id> --delay 1`) moves a real order to `DELIVERED`, and the full suite passes.

### Slice 10: Front-end page (stretch goal)

- **Goal:** One customer-facing page, served at `GET /`, that runs the whole Track C flow through the existing API: pick a restaurant, build and place an order, and watch it move with a live ETA. Spec: [requirements_frontend.md](requirements_frontend.md) and [design_frontend.md](design_frontend.md) (ADR-002).
- **Criteria:** TRK-25 to TRK-48 (TRK-25, 26, 27, 47 automated; the rest manual, V-01 to V-15).
- **Files:**
  - NEW `src/static/index.html`: the page (markup, one style block, one script block; plain JavaScript, no framework, no outside resources).
  - NEW `src/routes/pages.py`: `GET /` returning the file with `FileResponse`, `include_in_schema=False`.
  - MODIFIED `src/app.py`: includes the pages router.
  - NEW `tests/test_page.py`.
  - MODIFIED `docs/verification.md` (Slice 10 section, commit table, counts), `README.md`, and the two doc-only edits planned in design_frontend.md (`requirements.md` Out of Scope and Overview, `design.md` "Customer client" label).
- **Tests** (`tests/test_page.py`):
  - `test_trk25_root_serves_html_page`: `200`, `text/html`, and every element id from design_frontend.md.
  - `test_trk26_api_schema_unchanged`: the six API paths, written out by hand; `/` is not one.
  - `test_trk27_page_has_no_absolute_urls`: no `http://`, `https://`, `src="//`, `href="//` or `url(//` in the page.
  - `test_trk47_page_never_writes_html`: no `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write` or `eval(`.
  - **Page ↔ API contract** (added because the page is a separate client of the core API):
    - `test_trk26_trk27_trk51_page_calls_only_existing_api_endpoints`: the `api(...)` calls in the page's script are exactly the four allowed calls (never `PATCH`), and each is a real route with that method.
    - `test_trk28_trk29_trk34_trk35_trk49_api_returns_every_field_the_page_reads`: every field the page reads is in the real API responses, and the page's script reads each one.
- **Manual checks:** V-01 to V-15 (design_frontend.md, Testing Approach; steps in verification.md, Slice 10), recorded with the date, browser and version, and pass / fail.
- **Mutation checks:** point `GET /` at a missing file (`test_trk25` fails); add an `innerHTML` line (`test_trk47` fails); remove `include_in_schema=False` (`test_trk26` fails); make the page post to `/order` or read a renamed field (a contract test fails); manual: make polling always schedule the next request and re-run V-05 (requests continue after `DELIVERED`).
- **Done when:** the full suite and ruff pass, every V-xx check passes in one named browser, and the README states plainly that the page's JavaScript is checked by hand, not by pytest.

### Slice 11: Front-end page changes (2026-10-31)

- **Goal:** My changes after using the page: no delivery coordinate boxes; a Section 3 **Order Information** panel (restaurant, order number, recorded address, item lines, subtotal, total rounded to the nearest 5 cents, no tax); tracking moved to Section 4 with unreached steps left blank; a small order-number lookup box in the header. Spec: the Slice 11 amendments in [requirements_frontend.md](requirements_frontend.md) and [design_frontend.md](design_frontend.md).
- **Decided (2026-10-31):** rounding to the **nearest** 5 cents (remainder 1-2 down, 3-4 up); the page shows **both** the server's exact subtotal and the rounded total, display only, server unchanged; Sections 3 and 4 are **stacked panels**; Slice 10 committed as built first, these changes as their own slice.
- **Criteria:** TRK-32 (rewritten), TRK-34, TRK-36, TRK-44, TRK-45 (amended); TRK-49 to TRK-53 (new).
- **Files:** MODIFIED `src/static/index.html` (header lookup, Order Information, no coordinates, blank unreached steps), `tests/test_page.py`, `README.md`, `docs/verification.md` (Slice 11 section, counts), and the two front-end spec documents. No server code changes.
- **Tests** (`tests/test_page.py`, now 7):
  - NEW `test_trk32_page_never_sends_coordinates`: no `delivery_lat`, `delivery_lng`, `lat-input` or `lng-input` in the page.
  - `test_trk25_root_serves_html_page`: the new element ids.
  - `test_trk26_trk27_trk51_page_calls_only_existing_api_endpoints` (renamed): five calls now, adding `GET /orders/{id}` for the lookup.
  - `test_trk28_trk29_trk34_trk35_trk49_api_returns_every_field_the_page_reads` (renamed): adds the looked-up order and the order-item fields Order Information reads.
- **Manual checks:** V-04, V-06, V-07, V-12, V-15 revised; V-16 to V-20 new (bill, rounding, lookup).
- **Mutation checks:** add `delivery_lat: 0,` to the order body (`test_trk32` fails); lookup path `/order/` (calls contract fails); read `item.line_total` (fields contract fails); remove `id="lookup-message"` (`test_trk25` fails); manual: `Math.floor` in `roundToNearest5()` (V-16 shows `$72.80`).
- **Done when:** the full suite and ruff pass, and V-01 to V-20 pass in one named browser.

## After Slice 9

- Full regression run from a clean checkout using the README commands.
- Confirm every `TRK-xx` appears in at least one test name: `pytest --collect-only -q` and check the list against the Traceability table.
- Update the design.md diagrams if the code drifted from them (rubric: "the diagram matches the code").

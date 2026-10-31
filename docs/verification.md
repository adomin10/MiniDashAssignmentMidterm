# MiniDash - Track C: Live Order Tracking

## verification.md

## Overview

- This guide lets a reviewer check every slice of Live Order Tracking independently: run its tests, recompute its expected values by hand, break it on purpose to see the tests catch it, and watch it work in the running app.
- Each slice section stands on its own. Do **Part A** once, then any slice section in any order. **Part B** holds the final whole-feature checks.
- The slices, criteria (`TRK-xx`) and design are in [tasks.md](tasks.md), [requirements.md](requirements.md) and [design.md](design.md). Test names start with the criterion they prove (Ex: `test_trk03_...`).
- A section is added to this guide by each slice, in the same commit as the slice.

> **Drafting note:** Claude (Claude Code, Claude Opus 5.5) wrote this guide at my request. Every expected number in it was measured against the code before it was written down. See `AI_LOG.md`.

## Part A: Setup (once)

### A1. Requirements

- Python **3.11** (the project is developed and tested with 3.11.0), Git.
- Start from a fresh clone: `git clone <repository URL>`, then `cd` into it. Everything below runs from that folder, and nothing outside it is needed.
- Commands are for **Windows PowerShell**, run from the project folder. On macOS / Linux, use `.venv/bin/python` instead of `.venv\Scripts\python`; the live checks use PowerShell's `Invoke-RestMethod`, which can be replaced by `curl`.

### A2. Create the environment and run everything

```powershell
python -m venv .venv                      # if several Pythons are installed on Windows: py -3.11 -m venv .venv
.venv\Scripts\python --version                # must say Python 3.11.x
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest
.venv\Scripts\python -m ruff check .
.venv\Scripts\python -m ruff format --check .
```

Expected:

- `pytest`: every test passes. The count for each commit is in A3; at the latest commit it is the last row. One known warning (`StarletteDeprecationWarning ... httpx2`) is expected.
- `ruff check`: `All checks passed!`
- `ruff format --check`: `N files already formatted`

### A3. Check a slice at its own commit (optional)

Each slice is one commit, so each can be checked as it was when it was committed:

```powershell
git log --oneline                 # find the commit
git switch --detach <commit>      # look at the project as it was then
.venv\Scripts\python -m pytest    # compare with the table below
git switch main                   # come back to the latest version
```

| Commit | Content | Tests at that commit |
|---|---|---|
| `e4bc116` | Baseline (Appendix C) and project setup | 18 |
| `2520408` | Spec package: requirements, design, tasks | 18 |
| `9d78fd6` | Slice 1: status flow rules | 76 |
| `a4e6e41` | Ruff skips `docs/` | 76 |
| `aa25ef1` | Slice 2: ETA math | 92 |
| `49e7245` | Slice 3: tracking tables and restaurant locations | 97 |
| `420237c` | Slice 4: tracking starts at placement | 103 |
| `df9e086` | Slice 5: delivery coordinates on `POST /orders` | 118 |
| `cb1443f` | Slice 6: status flow enforced on `PATCH`, with history | 143 |
| `15b56c7` | Slice 7: ETA recomputed on every status change | 149 |
| `59800af` | This verification guide (Slices 1-7) | 149 |
| `095111d` | Slice 8: `GET /orders/{id}/tracking` with polling hint | 160 |
| `ef11430` | Slice 9: driver simulator script | 171 |
| `82c08b2` | Final checks: clean-checkout regression, traceability, design.md diagrams | 171 |
| `1d2a280` | Front-end page spec: `requirements_frontend.md`, `design_frontend.md` | 171 |
| `aa49789` | Slice 10: front-end page | 177 |
| `9f8db68` | Slice 11: front-end page changes (Order Information, lookup, no coordinates) | 178 |
| (`run.bat` commit) | `run.bat`: Windows quick start (no code or test change) | 178 |

> **Note:** `ruff format --check` reports `docs/design.md` at commits `2520408` and `9d78fd6`. That is real history: commit `a4e6e41` excludes `docs/` from ruff.

### A4. Tools for the live checks

**Start the app** in one terminal, on a throwaway database (`*.db` files are ignored by git):

```powershell
$env:MINIDASH_DB = "verify.db"
.venv\Scripts\python -m uvicorn src.main:app
```

Wait for `Uvicorn running on http://127.0.0.1:8000`. Leave it running.

**In a second terminal**, paste these helpers once:

```powershell
$api = "http://127.0.0.1:8000"
function Post-Order($json) {
    try { Invoke-RestMethod -Method Post -Uri "$api/orders" -ContentType "application/json" -Body $json }
    catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }
}
function Minutes-Until($eta) { [math]::Round(([datetime]$eta).ToUniversalTime().Subtract([datetime]::UtcNow).TotalMinutes) }
function Patch-Status($id, $status) {
    try {
        $r = Invoke-RestMethod -Method Patch -Uri "$api/orders/$id/status" -ContentType "application/json" -Body "{`"status`":`"$status`"}"
        $eta = if ($null -eq $r.estimated_arrival_at) { "null" } else { "in $(Minutes-Until $r.estimated_arrival_at) min" }
        "200 status=$($r.status) eta $eta"
    }
    catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }
}
function Get-Tracking($id) {
    try { Invoke-RestMethod "$api/orders/$id/tracking" | ConvertTo-Json -Depth 5 }
    catch { "$($_.Exception.Response.StatusCode.value__) $($_.ErrorDetails.Message)" }
}
```

**Look inside the database** (run it after stopping the app with Ctrl + C; the line `'@` must start at the beginning of its line):

```powershell
@'
import sqlite3
c = sqlite3.connect("verify.db")
for table in ("orders", "order_tracking", "order_status_history"):
    print(table)
    for row in c.execute(f"SELECT * FROM {table}"):
        print("  ", row)
'@ | .venv\Scripts\python -
```

**Clean up** after each live check:

```powershell
Remove-Item verify.db
$env:MINIDASH_DB = $null
```

> **Note:** Times are UTC with a `Z` (Ex: `2026-10-30T12:29:00Z`). The tests use a fixed clock at 12:00 UTC; the live app uses the real time, so live checks compare minutes, not clock times.

### A5. How to run a mutation check

1. Make sure you start clean: `git status` shows no changes.
2. Make the one edit given in the slice section and save.
3. Run the test file given there and compare with the expected failures.
4. Undo the edit: `git restore <file>` (safe here, because the file had no other changes).
5. Run `.venv\Scripts\python -m pytest` again; everything passes.

A mutation that no test catches means a rule is untested. Every mutation below is caught.

---

## Slice 1: Status flow rules (pure domain)

- **Delivers:** the allowed transitions and their checks, with no database and no HTTP. `PLACED -> PREPARING -> READY -> PICKED_UP -> DELIVERED`, plus `PLACED -> CANCELLED`. Everything else is rejected.
- **Criteria:** TRK-03, TRK-04, TRK-05 (rule level).
- **Code:** `src/tracking/status_flow.py`, `ConflictError` in `src/errors.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_status_flow.py -v
```

Expected: `58 passed`. `test_trk03_only_listed_transitions_are_allowed` alone runs 36 times, once per from / to pair.

**Check by hand**

- Open `tests/test_status_flow.py` and read the `EXPECTED` grid: rows are the current status, columns the requested one. Compare it with the status flow in [requirements.md](requirements.md). There should be exactly five `OK` cells (the four forward steps and `PLACED -> CANCELLED`), and `NO_CANCEL` only in the `CANCELLED` column, for `PREPARING`, `READY` and `PICKED_UP`.
- Open `src/tracking/status_flow.py` and compare `ALLOWED_TRANSITIONS` with the same flow.

**Mutation**

- In `src/tracking/status_flow.py`, change `frozenset({OrderStatus.PREPARING, OrderStatus.CANCELLED})` to `frozenset({OrderStatus.PREPARING, OrderStatus.READY, OrderStatus.CANCELLED})`.
- Run `.venv\Scripts\python -m pytest tests/test_status_flow.py`. Expected: `2 failed` (the `PLACED-READY` pair, and `next_status`).

**Passes when:** 58 tests pass, the grid matches the requirements, and the mutation is caught.

---

## Slice 2: ETA math (pure domain)

- **Delivers:** the distance (haversine), the travel minutes, and the ETA for each status, as pure functions.
- **Criteria:** TRK-13, TRK-14, TRK-15, TRK-16, TRK-17 (rule level).
- **Code:** `src/tracking/eta.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_eta.py -v
```

Expected: `16 passed`.

**Check by hand** (the constants are at the top of `src/tracking/eta.py`)

| Check | Working | Expected in `tests/test_eta.py` |
|---|---|---|
| Travel minutes | km rounded to 0.01, times 3, rounded **up**: 3.01 × 3 = 9.03 → 10 | `(3.01, 10)` |
| 1° of latitude | 6371 × π ÷ 180 = 111.1949 → 111.19 km | `111.19` |
| No coordinates | default 3.0 km → 9 minutes | `3.0` and `9` |
| ETA at `READY` | 12:25 + 5 pickup wait + 12 travel = 12:42 | `at(12, 42)` |
| Final status | no ETA | `None` |

**Mutation**

- In `src/tracking/eta.py`, change `MINUTES_PER_KM = 3` to `MINUTES_PER_KM = 2`.
- Run `.venv\Scripts\python -m pytest tests/test_eta.py`. Expected: `9 failed`.

**Passes when:** 16 tests pass, the hand-worked values match, and the mutation is caught.

---

## Slice 3: Schema and seed data

- **Delivers:** three new tables (`restaurant_locations`, `order_tracking`, `order_status_history`) and an index, appended to the schema without changing any baseline table; a location for each seeded restaurant.
- **Criteria:** none directly; this is the data TRK-01, TRK-08, TRK-13 and TRK-15 need.
- **Code:** end of `src/schema.sql`, `RESTAURANT_LOCATIONS` in `src/seed.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_schema.py tests/test_restaurants.py -v
```

Expected: `9 passed` (5 schema tests, plus the 4 baseline restaurant tests, which must pass unchanged).

**Check by hand**

- Run `git diff e4bc116 -- src/schema.sql`: only lines **added at the end** (no `-` lines).
- Compare the three new `CREATE TABLE` statements with **Data Changes** in [design.md](design.md).

**Live check** (no server needed):

```powershell
@'
from src.db import connect, init_db
init_db("verify.db")
c = connect("verify.db")
print([row[0] for row in c.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")])
print([tuple(row) for row in c.execute("SELECT * FROM restaurant_locations")])
'@ | .venv\Scripts\python -
Remove-Item verify.db
```

Expected: the list includes `order_status_history`, `order_tracking` and `restaurant_locations`; 5 location rows, all near latitude 40.7, longitude -74.0 (Manhattan).

**Mutation**

- In `src/seed.py`, delete the line `(3, 40.7831, -73.9712),  # Upper West Side`.
- Run `.venv\Scripts\python -m pytest tests/test_schema.py`. Expected: `2 failed`.

**Passes when:** 9 tests pass, the baseline statements are unchanged, and the mutation is caught.

---

## Slice 4: Tracking starts when an order is placed

- **Delivers:** placing an order also writes its tracking row (with the first ETA) and a `PLACED` history entry, in the same transaction and from one clock reading. `POST /orders` and `GET /orders/{id}` return `estimated_arrival_at`.
- **Criteria:** TRK-01, TRK-13 (at placement), TRK-16, TRK-18.
- **Code:** `src/services/tracking.py` (`start_tracking`), `src/repository/tracking.py`, `place_order` in `src/services/orders.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_tracking_placement.py -v
```

Expected: `6 passed`.

**Check by hand**

- Restaurant 1 has `avg_prep_minutes` **20** (`src/seed.py`); with no coordinates, travel is 3.0 km × 3 = **9** minutes. With the test clock at 12:00: 12:00 + 20 + 9 = **12:29**. Restaurant 5 (prep 12): **12:21**. Both appear in the test.
- In `place_order`, `clock()` is called once (`placed_at`), and `start_tracking` is called inside `with conn:`.

**Live check** (A4 server running)

```powershell
$o = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"1 Test St"}'
$o.status                                   # PLACED
Minutes-Until $o.estimated_arrival_at       # 29
Post-Order '{"restaurant_id":999,"items":[{"menu_item_id":1,"quantity":1}],"address":"x"}'   # 422 ... UNKNOWN_RESTAURANT
```

Stop the server and run the database snippet from A4. Expected: one row in each table. The history row is `PLACED`, with the same time as the order's `created_at`. The rejected order wrote nothing.

**Mutation**

- In `src/services/orders.py`, change `placed_at.isoformat(),` to `clock().isoformat(),` (a second clock reading).
- Run `.venv\Scripts\python -m pytest tests/test_tracking_placement.py`. Expected: `1 failed` (`test_trk01_trk18_created_at_and_history_use_one_clock_read`).

**Passes when:** 6 tests pass, the live ETA is 29 minutes out, the history matches `created_at`, and the mutation is caught.

---

## Slice 5: Delivery coordinates on POST /orders

- **Delivers:** optional `delivery_lat` / `delivery_lng`. Both or neither; latitude -90 to 90 and longitude -180 to 180, limits included; `NaN` and `Infinity` rejected. A bad pair returns 422 `INVALID_COORDINATES` and stores nothing. Good coordinates are stored and used for the distance.
- **Criteria:** TRK-15 (end to end), TRK-20.
- **Code:** `check_coordinates` in `src/services/orders.py`, `OrderCreate` in `src/models.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_order_coordinates.py -v
```

Expected: `15 passed`.

**Check by hand**

- Delivering at restaurant 1's own location (40.7158, -73.9970) is 0 km, so the ETA is prep only: 12:00 + 20 = **12:20**.
- 0.01° due north is 6371 × π ÷ 180 × 0.01 = 1.112 → **1.11** km → 1.11 × 3 = 3.33 → **4** minutes → **12:24**.
- In `check_coordinates`, the range check is written as `not (-90 <= lat <= 90 and ...)`. Written as `lat < -90 or lat > 90 ...` it would let `NaN` through, because every comparison with `NaN` is false.

**Live check** (A4 server running)

```powershell
$o = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x","delivery_lat":40.7158,"delivery_lng":-73.9970}'
Minutes-Until $o.estimated_arrival_at       # 20
Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x","delivery_lat":40.7}'                    # 422 ... INVALID_COORDINATES
Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x","delivery_lat":91,"delivery_lng":0}'     # 422 ... INVALID_COORDINATES
Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x","delivery_lat":NaN,"delivery_lng":0}'    # 422 ... INVALID_COORDINATES
```

Stop the server and run the database snippet. Expected: only one order. Its `order_tracking` row holds `40.7158, -73.997`.

**Mutation**

- In `src/services/orders.py`, change `not (-90 <= lat <= 90 and` to `not (-90 <= lat <= 91 and`.
- Run `.venv\Scripts\python -m pytest tests/test_order_coordinates.py`. Expected: `1 failed` (the `90.000001` case).

**Passes when:** 15 tests pass, the live results match, only the valid order is stored, and the mutation is caught.

---

## Slice 6: Enforce transitions on PATCH /orders/{id}/status, with history

- **Delivers:** `PATCH /orders/{id}/status` follows the status flow. Checks run in this order: unknown status → 422 `UNKNOWN_STATUS`; unknown order → 404 `ORDER_NOT_FOUND`; transition not allowed → 409 `CANCEL_NOT_ALLOWED` or `INVALID_TRANSITION`. An allowed change updates the status only if no other request changed it first (`WHERE id = ? AND status = ?`), and appends a history row in the same transaction. A rejected change writes nothing.
- **Criteria:** TRK-02 to TRK-08 (TRK-08 for status and history).
- **Code:** `change_status` in `src/services/tracking.py`, `update_status_if` in `src/repository/tracking.py`, the 409 handler in `src/routes/error_handlers.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_status_transitions.py -v
```

Expected: `25 passed`. The tests that should "change nothing" compare a snapshot of the order's status, history and tracking row before and after.

**Check by hand**

- In `change_status`, the order of calls is `parse_status`, then `get_order_for_tracking` (404), then `validate_transition`, then `clock()`, then, inside `with conn:`, `update_status_if` and `add_history`.
- `test_trk07_stale_read_loses_the_race` simulates a request that read the order just before another request moved it: the conditional update changes 0 rows and returns 409.

**Live check** (A4 server running)

```powershell
$null = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x"}'
Patch-Status 1 READY        # 409 INVALID_TRANSITION (skips PREPARING)
Patch-Status 1 PREPARING    # 200 status=PREPARING eta in 29 min
Patch-Status 1 CANCELLED    # 409 CANCEL_NOT_ALLOWED ... (current status: PREPARING).
Patch-Status 1 PREPARING    # 409 INVALID_TRANSITION (same status)
Patch-Status 1 READY        # 200 status=READY eta in 14 min
Patch-Status 1 PICKED_UP    # 200 status=PICKED_UP eta in 9 min
Patch-Status 1 DELIVERED    # 200 status=DELIVERED eta null
Patch-Status 1 PLACED       # 409 INVALID_TRANSITION (DELIVERED is final)
Patch-Status 1 shipped      # 422 UNKNOWN_STATUS
Patch-Status 999 PREPARING  # 404 ORDER_NOT_FOUND
Patch-Status 999 SHIPPED    # 422 UNKNOWN_STATUS (status is checked before the order)
```

Stop the server and run the database snippet. Expected: `order_status_history` has exactly 5 rows for order 1: `PLACED, PREPARING, READY, PICKED_UP, DELIVERED`, with times in order. The 6 rejected requests added nothing.

**Mutation**

- In `src/repository/tracking.py`, change `"UPDATE orders SET status = ? WHERE id = ? AND status = ?", (new, order_id, expected)` to `"UPDATE orders SET status = ? WHERE id = ?", (new, order_id)`.
- Run `.venv\Scripts\python -m pytest tests/test_status_transitions.py`. Expected: `1 failed` (`test_trk07_stale_read_loses_the_race`).

**Passes when:** 25 tests pass, every live response matches, the history holds exactly the 5 accepted statuses, and the mutation is caught.

---

## Slice 7: ETA recomputed on every status change

- **Delivers:** every allowed status change stores a new ETA in the same transaction: the time of the change plus the minutes left for the new status. `DELIVERED` and `CANCELLED` set it to `null`. A rejected change leaves it as it was.
- **Criteria:** TRK-08 (with ETA), TRK-13, TRK-17.
- **Code:** `change_status` in `src/services/tracking.py`, `update_status_if` and `get_order_for_tracking` in `src/repository/tracking.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_eta_updates.py -v
```

Expected: `6 passed`. `test_trk13_worked_example` is the worked example from [design.md](design.md) (ETA Model), exactly.

**Check by hand** (the worked example: prep 20, 4.00 km, so travel is 12 minutes)

- The test's delivery point is 0.036° due north of restaurant 1: 6371 × π ÷ 180 × 0.036 = 4.003 → **4.00** km → 4.00 × 3 = **12** minutes.

| Change | Clock | Working | ETA |
|---|---|---|---|
| `PLACED` | 12:00 | + 20 prep + 12 travel | 12:32 |
| `PREPARING` | 12:05 | + 20 prep + 12 travel | 12:37 |
| `READY` | 12:25 | + 5 pickup wait + 12 travel | 12:42 |
| `PICKED_UP` | 12:31 | + 12 travel | 12:43 |
| `DELIVERED` | 12:44 | final | null |

**Live check** (A4 server running; "eta in N min" is measured from the moment of the change, so N is the minutes for that status)

```powershell
$o = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x","delivery_lat":40.7518,"delivery_lng":-73.9970}'
Minutes-Until $o.estimated_arrival_at       # 32
Patch-Status 1 PREPARING                    # 200 status=PREPARING eta in 32 min
Patch-Status 1 READY                        # 200 status=READY eta in 17 min
Patch-Status 1 PICKED_UP                    # 200 status=PICKED_UP eta in 12 min
Patch-Status 1 DELIVERED                    # 200 status=DELIVERED eta null
$o2 = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x"}'
Patch-Status 2 READY                        # 409, and order 2's ETA must not change:
(Invoke-RestMethod "$api/orders/2").estimated_arrival_at -eq $o2.estimated_arrival_at   # True
Patch-Status 2 CANCELLED                    # 200 status=CANCELLED eta null
```

**Mutation**

- In `src/tracking/eta.py`, change `PICKUP_WAIT_MINUTES = 5` to `PICKUP_WAIT_MINUTES = 0`.
- Run `.venv\Scripts\python -m pytest tests/test_eta_updates.py`. Expected: `1 failed` (`test_trk13_worked_example`).

**Passes when:** 6 tests pass, the worked example matches by hand and live, a rejected change keeps the ETA, and the mutation is caught.

---

## Slice 8: GET /orders/{id}/tracking with polling hint

- **Delivers:** the customer-facing tracking endpoint. It returns the order id, current status, current ETA, the full status history (oldest first; entries with the same time in the order they were recorded), and `poll_after_seconds`: `5` while the order is active, `null` once it is `DELIVERED` or `CANCELLED` (stop polling). An unknown order is 404 `ORDER_NOT_FOUND`.
- **Criteria:** TRK-06 (tracking), TRK-09, TRK-10, TRK-11, TRK-12, TRK-18.
- **Code:** `src/routes/tracking.py`, `get_tracking` and `POLL_AFTER_SECONDS` in `src/services/tracking.py`, `list_history` in `src/repository/tracking.py`, `Tracking` and `HistoryEntry` in `src/models.py`.

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_tracking_endpoint.py -v
```

Expected: `11 passed`. `test_trk09_tracking_returns_full_shape` compares the whole response with a hard-coded JSON body.

**Check by hand**

- In `test_trk09_tracking_returns_full_shape`, the order is placed at 12:00 and moved to `PREPARING` at 12:05, with no coordinates: ETA = 12:05 + 20 prep + 9 travel = **12:34**, and the history has two entries, `PLACED` at 12:00 then `PREPARING` at 12:05.
- In `list_history`, the SQL ends with `ORDER BY changed_at, id`: by time, and by insertion order for equal times.
- In `get_tracking`, `poll_after_seconds` is `None if status in TERMINAL else POLL_AFTER_SECONDS`.

**Live check** (A4 server running, helpers pasted, including `Get-Tracking`)

```powershell
$null = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x"}'
Get-Tracking 1              # status PLACED, 1 history entry (PLACED), poll_after_seconds 5
Patch-Status 1 PREPARING    # 200
Get-Tracking 1              # 2 history entries, PLACED first, then PREPARING
Patch-Status 1 CANCELLED    # 409 CANCEL_NOT_ALLOWED
Patch-Status 1 READY        # 200
Patch-Status 1 PICKED_UP    # 200
Patch-Status 1 DELIVERED    # 200
Get-Tracking 1              # status DELIVERED, estimated_arrival_at null, 5 history entries, poll_after_seconds null
Get-Tracking 999            # 404 ORDER_NOT_FOUND
```

Expected: every history time is in UTC with a `Z`, and the rejected cancel added no history entry.

**Optional: watch polling live** (needs a third terminal; paste the helpers there too)

In terminal 2, place an order and start a client that polls as the server tells it to:

```powershell
$null = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x"}'
do {
    $t = Invoke-RestMethod "$api/orders/2/tracking"
    "{0:HH:mm:ss}  {1,-10} history={2}  next poll in: {3}" -f (Get-Date), $t.status, $t.history.Count, $t.poll_after_seconds
    if ($t.poll_after_seconds) { Start-Sleep -Seconds $t.poll_after_seconds }
} while ($t.poll_after_seconds)
"stopped polling: order is $($t.status)"
```

In terminal 3, move the order a step at a time: `Patch-Status 2 PREPARING`, `Patch-Status 2 READY`, `Patch-Status 2 PICKED_UP`, `Patch-Status 2 DELIVERED`. Expected: terminal 2 prints a line every 5 seconds and picks up each new status and history count. After `DELIVERED` it prints `stopped polling: order is DELIVERED` and ends by itself.

**Mutation**

- In `src/repository/tracking.py`, change `" ORDER BY changed_at, id",` to `" ORDER BY id DESC",`.
- Run `.venv\Scripts\python -m pytest tests/test_tracking_endpoint.py`. Expected: `4 failed`.

**Passes when:** 11 tests pass, the live responses match (poll hint `5` while active, `null` when final), and the mutation is caught.

---

## Slice 9: Driver simulator script

- **Delivers:** `scripts/simulate_driver.py`, which moves one order forward to `DELIVERED` over HTTP only (never the database). It reads the order from `GET /orders/{id}/tracking`, waits `--delay` seconds before each step, sends one `PATCH` per step, and prints each new status and ETA. It never sends `CANCELLED`. On an API error it prints the error code and exits with code 1. An order that is already `DELIVERED` or `CANCELLED` gets "nothing to advance" and exit code 0. An unreachable API gets an error message and exit code 1.
- **Criteria:** TRK-21, TRK-22, TRK-23, TRK-24.
- **Code:** `scripts/simulate_driver.py` (`run`, `http_sender`, `main`).

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_simulate_driver.py -v
```

Expected: `11 passed`. The tests run the simulator against the real app through `TestClient`, with a fake `sleep` that records each delay instead of waiting, so the whole file runs in a few seconds.

**Check by hand**

- In `test_trk21_advances_placed_order_to_delivered`, every step happens at the fixed test clock (12:00) with no coordinates (3.0 km = 9 travel minutes). The printed ETAs are 12:29 for `PLACED` and `PREPARING` (20 prep + 9), 12:14 for `READY` (5 + 9), 12:09 for `PICKED_UP` (9), then `none`.
- The same test's `events` list shows the order of calls: one `GET`, then `sleep` before each of the four `PATCH`es.
- In `run`, the next status always comes from `next_status()` (Slice 1), which never returns `CANCELLED`.

**Live check** (A4 server running; the simulator is a separate program, so run it in the second terminal)

```powershell
$null = Post-Order '{"restaurant_id":1,"items":[{"menu_item_id":1,"quantity":1}],"address":"x","delivery_lat":40.7518,"delivery_lng":-73.9970}'
.venv\Scripts\python -m scripts.simulate_driver 1 --delay 1
$LASTEXITCODE                                                # 0
.venv\Scripts\python -m scripts.simulate_driver 1 --delay 1      # Order 1 is already DELIVERED: nothing to advance.
$LASTEXITCODE                                                # 0
.venv\Scripts\python -m scripts.simulate_driver 999 --delay 0    # Error ORDER_NOT_FOUND: Order 999 does not exist.
$LASTEXITCODE                                                # 1
```

Expected for the first run: five lines, one about every second: `PLACED`, `PREPARING`, `READY`, `PICKED_UP`, each with an ETA, then `DELIVERED, ETA none`. With this 4.00 km order the ETAs are about 32, 32, 17 and 12 minutes after each line is printed. Afterwards, `Get-Tracking 1` shows the 5 history entries.

Then stop the server (Ctrl + C) and run the simulator once more: `.venv\Scripts\python -m scripts.simulate_driver 1 --delay 0`. Expected: `Error: cannot reach the API at http://127.0.0.1:8000: ...`, and `$LASTEXITCODE` is `1`.

**Demo tip:** run the Slice 8 polling client in one terminal and the simulator in another, with `--delay 6`. The polling client picks up each step and stops by itself at `DELIVERED`.

**Mutation**

- In `scripts/simulate_driver.py`, delete the line `        sleep(delay)` (the wait before each step).
- Run `.venv\Scripts\python -m pytest tests/test_simulate_driver.py`. Expected: `2 failed`.

**Passes when:** 11 tests pass, the live run reaches `DELIVERED` with exit code 0, the final-order, unknown-order and server-down runs behave as above, and the mutation is caught.

---

## Slice 10: Front-end page (stretch goal)

> **Note:** Slice 11 changed the page. On the current version, use Slice 11's versions of V-04, V-06, V-07, V-12 and V-15 (the coordinate boxes and the order summary below are gone), and its test count (7). Everything else in this section still applies.

- **Delivers:** one customer-facing page at `GET /` (`src/static/index.html`) that runs the whole feature in a browser through the existing API: pick a restaurant, build and place an order, and watch it move with a live ETA. The page only calls `GET /restaurants`, `GET /restaurants/{id}/menu`, `POST /orders` and `GET /orders/{id}/tracking`, and never changes an order's status. `GET /` is kept out of `/docs`.
- **Criteria:** TRK-25 to TRK-48 ([requirements_frontend.md](requirements_frontend.md)). TRK-25, TRK-26, TRK-27 and TRK-47 have automated tests; the page's behavior is checked by hand (V-01 to V-15 below), because pytest cannot run the page's JavaScript.
- **Code:** `src/static/index.html`, `src/routes/pages.py`, `src/app.py` (router registered). Design: [design_frontend.md](design_frontend.md) (ADR-002).

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_page.py -v
```

Expected: `7 passed` on the current version (6 at Slice 10's own commit, `aa49789`; Slice 11 added one). Two of them test the contract between the page and the core API: `test_trk26_trk27_trk51_page_calls_only_existing_api_endpoints` (the calls in the page's script are exactly the four above, and each is a real route) and `test_trk28_trk29_trk34_trk35_trk49_api_returns_every_field_the_page_reads` (every field the page reads is in the real responses).

**Check by hand**

- Open `src/static/index.html`. Every `fetch` goes through `api()`; every `api(...)` call uses a relative path (Ex: `"/restaurants"`); nothing from the API or the form is written with anything but `textContent`.
- Start the app (A4) and open `http://127.0.0.1:8000/docs`: `/` is not listed.

**Mutation**

- In `src/static/index.html`, change `api("POST", "/orders", body)` to `api("POST", "/order", body)` (the page would post to a path the API does not have).
- Run `.venv\Scripts\python -m pytest tests/test_page.py`. Expected: `1 failed`.

### Browser checks (V-01 to V-15)

These are the manual checks from [design_frontend.md](design_frontend.md), Testing Approach. Do them in **one** current desktop browser and fill in the record table at the end.

**Before you start**

1. Start the app as in A4 (terminal 1), on the throwaway database: `$env:MINIDASH_DB = "verify.db"`, then `.venv\Scripts\python -m uvicorn src.main:app`.
2. Open `http://127.0.0.1:8000/` in the browser.
3. Open the developer tools (F12) and select the **Network** tab. It lists every request the page sends; click one to see its request body (**Payload**) and response.
4. In a second terminal, paste the A4 helpers (V-08 uses `Invoke-RestMethod` from there).
5. Times on the page are in your local time. Order ids grow by one with every order placed.

| Check | Criteria | Steps | Expected |
|---|---|---|---|
| **V-01** | TRK-27, TRK-28 | Load (or reload) the page. | All 5 restaurants are listed with name, cuisine, hours and prep time, matching `GET /restaurants` in `/docs` (Ex: "Lotus Garden Chinese, 11:00-22:00 · 20 min prep"). In the Network tab every request goes to `127.0.0.1:8000`, and there is no request for `/favicon.ico`. |
| **V-02** | TRK-29 | Pick **Nonna's Kitchen**. | The menu shows Margherita Pizza `$16.00`, Spaghetti Carbonara `$17.50`, Tiramisu `$8.50` (as `GET /restaurants/2/menu`), every quantity box at `0`. |
| **V-03** | TRK-31 | With every quantity at 0, press **Place order**. | "Pick at least one item: set a quantity of 1 or more." appears in red, and **no** `POST /orders` appears in the Network tab. |
| **V-04** | TRK-30, TRK-32, TRK-34, TRK-35, TRK-36, TRK-38 | Set Tiramisu to `2`, type an address (Ex: `350 5th Ave, New York, NY`), leave both coordinate boxes empty, press **Place order**. | The summary shows "Order #N · `$17.00`" and the address. Tracking shows `[x] PLACED` with a local time to the second; the other 4 steps "not reached yet". The ETA is the placement time **+ 34 min** (25 prep + 9 travel), to the minute. The `POST /orders` payload has no `delivery_lat` or `delivery_lng`. |
| **V-05** | TRK-36, TRK-38, TRK-40, TRK-41 | With that order on screen, run in terminal 2: `.venv\Scripts\python -m scripts.simulate_driver N --delay 6` (N from "Order #N"). | Each new status appears within about 5 s, marked `[x]` with its time. The ETA changes at `READY` (+14 min from that moment) and `PICKED_UP` (+9 min); at `PREPARING` it moves by only the 6 s delay, so to the minute it may look the same. At `DELIVERED` the ETA shows **Delivered** and the page says "Tracking ended." After that, no more `tracking` requests appear in the Network tab. |
| **V-06** | TRK-32, TRK-45 | Pick a restaurant, set a quantity, type an address, fill in **only** the latitude (Ex: `40.7`), press **Place order**. | A `POST /orders` is sent, and "INVALID_COORDINATES: Send both delivery_lat and delivery_lng, or neither." appears in red. No new order summary appears (an earlier order's summary, if any, stays). |
| **V-07** | TRK-45 | Clear the latitude, set a quantity, leave the address **empty**, press **Place order**. | A `POST /orders` is sent, and "VALIDATION_ERROR: The request body or parameters are invalid." appears. No new order summary appears. |
| **V-08** | TRK-37, TRK-39, TRK-41 | Place a new order. In terminal 2: `Patch-Status N CANCELLED` (or send it from `/docs`). | Within about 5 s the tracking panel lists `PLACED` and `CANCELLED`, each with its time, then "This order was cancelled."; the ETA shows **Cancelled**; "Tracking ended."; no more `tracking` requests. |
| **V-09** | TRK-42 | Place a new order. While it is tracked, stop uvicorn (Ctrl + C in terminal 1). Wait about 15 s, then start it again with the **same** command in the same terminal. | While it is down: "Lost connection to the server. Trying again in 5 s." and the last status stays on screen; failed `tracking` requests appear about every 5 s. After the restart: "Updating every 5 s" again and tracking continues (the database file is kept on restart). |
| **V-10** | TRK-33 | In the Network tab, set throttling to **Slow 4G** (or **3G**). Place a new order by **double-clicking** Place order. Set throttling back to **No throttling**. | Exactly **one** `POST /orders` is sent, and the button is greyed out (disabled) until its response arrives. |
| **V-11** | TRK-44 | Place order A. While it is tracked, place order B. Watch the Network tab for 15 s. | After B's `201`, `tracking` requests go only to B's id; the heading shows "Order #B" and A's details never come back. |
| **V-12** | TRK-47 | Place an order with the address `<b>bold</b><img src=x>`. | The summary shows exactly that text, characters and all: no bold text, no broken-image icon. |
| **V-13** | TRK-43 | Place a new order. While it is tracked, stop uvicorn and start it on a new, empty database: `$env:MINIDASH_DB = "verify_frontend.db"; .venv\Scripts\python -m uvicorn src.main:app`. | The page shows "ORDER_NOT_FOUND: Order N does not exist." in red and "Tracking stopped."; no more `tracking` requests. Then stop uvicorn, run `$env:MINIDASH_DB = "verify.db"` and start it again for the remaining checks (`verify_frontend.db` is ignored by git; delete it at the end). |
| **V-14** | TRK-46 | (a) In `src/static/index.html`, change `api("GET", "/restaurants")` to `api("GET", "/restaurantz")` and **reload** the page (F5; the browser may otherwise reuse its cached copy, since `GET /` sends no `Cache-Control` header). Then undo the edit (`git restore src/static/index.html`) and reload. (b) Stop uvicorn and pick a different restaurant. Start uvicorn again. | (a) "HTTP 404: The request was rejected." appears in red; after undoing and reloading, the restaurants are back. (b) "Could not reach the server." appears in red. |
| **V-15** | TRK-48 | Look at the page with an error on screen (Ex: from V-06). | Header red (`#C62828`) with white text; body white with black text; orange only on borders and trims, never on text; error text pure red (`#FF0000`). |

**Mutation (manual):** in `src/static/index.html`, find `pollState.textContent = "Tracking ended.";` and add on the next line, before `return;`: `pollTimer = setTimeout(() => pollOnce(orderId), 5000);`. Reload the page (F5) and re-run V-05: `tracking` requests must keep appearing after `DELIVERED`. Then `git restore src/static/index.html`, reload, and re-run V-05: they must stop. Record both runs.

**Clean up:** stop uvicorn, then `Remove-Item verify.db, verify_frontend.db -ErrorAction SilentlyContinue` and `$env:MINIDASH_DB = $null`.

**Record** (one browser for all checks):

Browser and version: ____________________  Date: ____________  Checked by: ____________________

| Check | Pass / Fail | Notes |
|---|---|---|
| V-01 to V-15, one row each | | |
| Manual mutation (fails, then passes after restore) | | |

> **Pre-check by Claude (2026-10-30), not a substitute for the record above:** every check V-01 to V-15 and the manual mutation were run automatically in headless Chrome 156.0.8078.79, driving this page against a live uvicorn through the browser's DevTools protocol (a throwaway script outside the repository; no package installed): 29 of 29 checks passed. V-10 used real (trusted) mouse input for the double click.

**Passes when:** `tests/test_page.py` passes (6), its mutation is caught, and every row of the record is Pass in the named browser.

---

## Slice 11: Front-end page changes

- **Delivers:** the page changes of 2026-10-31. No delivery coordinate boxes (every order from the page uses the 3.0 km default). Section 3, **Order Information**: restaurant, order number, recorded address, one line per item, the server's exact subtotal, and the total rounded to the nearest 5 cents (remainder 1-2 cents down, 3-4 up), no tax. Section 4, **Tracking Order #N**: unreached steps left blank. A small **Order #** lookup box in the header. The server is unchanged.
- **Criteria:** TRK-32 (rewritten), TRK-34, TRK-36, TRK-44, TRK-45 (amended), TRK-49 to TRK-53 (new). See the Slice 11 amendments in [requirements_frontend.md](requirements_frontend.md).
- **Code:** `src/static/index.html` (`showOrder`, `roundToNearest5`, `lookupOrder`, `renderTracking`, the header and the right-hand column).

**Automated check**

```powershell
.venv\Scripts\python -m pytest tests/test_page.py -v
```

Expected: `7 passed`, including `test_trk32_page_never_sends_coordinates` and the two page ↔ API contract tests, which now expect five calls (`GET /orders/{id}` added for the lookup) and the order-item fields that Order Information reads.

**Check by hand**

- Order Information's example (TRK-49): 3 × `$12.95` = `$38.85`, 2 × `$13.50` = `$27.00`, 1 × `$6.99` = `$6.99`; subtotal `$72.84`. Rounded to the nearest 5 cents: `7284 / 5 = 1456.8` -> `1457 × 5 = 7285` -> **`$72.85`**.
- Rounding down (TRK-50): 3 × `$6.99` = `$20.97`; `2097 / 5 = 419.4` -> `419 × 5 = 2095` -> **`$20.95`**.
- In `src/static/index.html`, `roundToNearest5()` is `Math.round(cents / 5) * 5`, and the subtotal and line totals come straight from the server's `total_cents` and `line_total_cents`.

**Mutation**

- In `src/static/index.html`, change `address: document.getElementById("address-input").value,` to `address: document.getElementById("address-input").value, delivery_lat: 0,` (the page would send a coordinate again).
- Run `.venv\Scripts\python -m pytest tests/test_page.py`. Expected: `1 failed`.

### Browser checks (V-16 to V-20, and the revised ones)

Same setup as Slice 10 (**Before you start**). Slice 11 replaces these Slice 10 checks; do these versions on the current page:

| Check | Criteria | Steps | Expected |
|---|---|---|---|
| **V-04** (revised) | TRK-30, TRK-32, TRK-34, TRK-35, TRK-36, TRK-38, TRK-49 | Pick **Nonna's Kitchen**, set Tiramisu to `2`, type an address, press **Place order**. | There are no coordinate boxes. Order Information: Nonna's Kitchen, "#N", the address, "2 × Tiramisu @ $8.50" with `$17.00`, Subtotal `$17.00`, Total `$17.00`. Section 4: `[x] PLACED` with its time; the other four steps show `[ ]` and the name with nothing after it. ETA = placement + 34 min. The `POST /orders` payload has no `delivery_lat` or `delivery_lng`. |
| **V-06** (revised) | TRK-30, TRK-45 | Set one quantity to `101`, press **Place order**. | A `POST /orders` is sent; "VALIDATION_ERROR: The request body or parameters are invalid." appears in red; Order Information does not change. |
| **V-07** (revised) | TRK-45 | Set a quantity, leave the address empty, press **Place order**. | "VALIDATION_ERROR: ..." appears; Order Information does not change. |
| **V-12** (revised) | TRK-47 | Place an order with the address `<b>bold</b><img src=x>`. | Order Information's "Deliver to" shows exactly that text: no bold, no broken image. |
| **V-15** (revised) | TRK-48 | Look at the page with an error on screen and a lookup prompt showing (Ex: after V-20). | As in Slice 10, and the lookup prompt in the header is white. |
| **V-16** | TRK-49, TRK-50 | Pick **Casa Verde**; set Carne Asada Tacos `3`, Chicken Burrito `2`, Chips and Guacamole `1`; type an address; press **Place order**. | Order Information: Casa Verde, "#N", the address; "3 × Carne Asada Tacos @ $12.95" `$38.85`, "2 × Chicken Burrito @ $13.50" `$27.00`, "1 × Chips and Guacamole @ $6.99" `$6.99`; Subtotal **`$72.84`**; Total (nearest 5¢) **`$72.85`**; "No tax is applied." |
| **V-17** | TRK-50 | Order 3 × Chips and Guacamole. Then order 1 × Carne Asada Tacos. | First: Subtotal **`$20.97`**, Total **`$20.95`** (rounded down). Second: both **`$12.95`**. |
| **V-18** | TRK-51, TRK-44 | Place order A, then order B. Type A's number into the header box and press **Enter** (once more with **Show**). Watch the Network tab for 15 s. | Sections 3 and 4 switch to order A; one `GET /orders/A` per lookup; `tracking` requests go to A only, none to B after the switch. The prompt is empty. |
| **V-19** | TRK-52 | Press **Show** with the box empty, then with `abc`, `0`, `2.5`. | "Enter an order number." for the empty box; "Order numbers are whole numbers, 1 or more." for the others. No request appears in the Network tab, and nothing else on the page changes. |
| **V-20** | TRK-53 | With an order shown, look up `999`, then `99999999999999999999`. | "Order 999 was not found." (and the same for the long number); Sections 3 and 4 still show, and keep tracking, the order shown before. |

**Mutation (manual):** in `src/static/index.html`, change `return Math.round(cents / 5) * 5;` to `return Math.floor(cents / 5) * 5;`, reload (F5) and re-run V-16: the total shows **`$72.80`**. Then `git restore src/static/index.html`, reload, and re-run V-16: **`$72.85`** again. Record both runs.

**Record** (same browser as Slice 10):

| Check | Pass / Fail | Notes |
|---|---|---|
| V-04, V-06, V-07, V-12, V-15 (revised), V-16 to V-20, one row each | | |
| Manual mutation (fails, then passes after restore) | | |

> **Pre-check by Claude (2026-10-31), not a substitute for the record above:** the whole browser checklist on the Slice 11 page (V-01 to V-20, with the revised checks) and both manual mutations (polling and rounding) were run automatically in headless Chrome 156.0.8078.79 against a live uvicorn, the same way as for Slice 10: 38 of 38 checks passed. The V-18 lookup used a real Enter key press.

**Passes when:** `tests/test_page.py` passes (7), its mutation is caught, and every row of the record is Pass.

---

## Part B: Final checks (after Slice 9)

These are the whole-feature checks from **After Slice 9** in [tasks.md](tasks.md). Run them on a fresh clone.

**B1. Regression from a clean checkout.** Do Part A2 in a fresh clone. Expected: the latest count from A3 (178), `All checks passed!`, and `N files already formatted`. Then start the app (A4) and run the simulator on a new order (Slice 9 live check).

**B2. Every criterion has a test.** List the criterion IDs that appear in test names:

```powershell
.venv\Scripts\python -m pytest --collect-only -q | Select-String -Pattern "trk\d\d" -AllMatches | ForEach-Object { $_.Matches.Value } | Sort-Object -Unique
```

Expected: 34 IDs: `trk01` to `trk29` with no `trk19` (TRK-19 was removed from [requirements.md](requirements.md); TRK-16 covers it), plus `trk32`, `trk34`, `trk35`, `trk47`, `trk49` and `trk51`. The other front-end criteria (TRK-30, TRK-31, TRK-33, TRK-36 to TRK-46, TRK-48, TRK-50, TRK-52, TRK-53) are checked by hand (Slices 10 and 11, V-01 to V-20). Compare them with the **Traceability** table in [tasks.md](tasks.md), which also names the test file for each one.

**B3. Only the clock reads the real time** (TRK-18, tasks.md assumption A6):

```powershell
Get-ChildItem -Recurse -Include *.py src, scripts | Select-String -Pattern "datetime.now", "utcnow", "date.today", "time.time()" -SimpleMatch
```

Expected: exactly one line, `src\clock.py`: `return datetime.now(UTC)`.

**B4. The diagrams match the code.** Open [design.md](design.md) and compare:

- **Component Diagram:** every arrow is a real import or HTTP call. Ex: `simulate_driver.py` calls `GET .../tracking` on `routes/tracking.py` and `PATCH .../status` on `routes/orders.py`, and imports `next_status` from `tracking/status_flow.py`; `services/orders.py` calls `services/tracking.py` (`start_tracking`), never the other way around.
- **Status Change - Sequence Diagram:** the calls in `change_status` (`src/services/tracking.py`) happen in the drawn order: `parse_status`, `get_order_for_tracking`, `validate_transition`, `clock()`, `distance_km`, `compute_eta`, then inside `with conn:` `update_status_if` and `add_history`.
- **Status Flow - State Diagram:** the same arrows as `ALLOWED_TRANSITIONS` in `src/tracking/status_flow.py`.
- **Front-end diagrams** ([design_frontend.md](design_frontend.md)): the component diagram's arrows from the browser are the five `api(...)` calls in `src/static/index.html` plus `GET /` (`src/routes/pages.py`); the polling state diagram matches `pollOnce()` (number: wait and poll again; `null`: ended; status 0: retry; other error: stopped).

**Passes when:** B1 to B3 match exactly, and every B4 comparison holds.

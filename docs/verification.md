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
| (latest commit) | Final checks: clean-checkout regression, traceability, design.md diagrams | 171 |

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

## Part B: Final checks (after Slice 9)

These are the whole-feature checks from **After Slice 9** in [tasks.md](tasks.md). Run them on a fresh clone.

**B1. Regression from a clean checkout.** Do Part A2 in a fresh clone. Expected: the latest count from A3 (171), `All checks passed!`, and `N files already formatted`. Then start the app (A4) and run the simulator on a new order (Slice 9 live check).

**B2. Every criterion has a test.** List the criterion IDs that appear in test names:

```powershell
.venv\Scripts\python -m pytest --collect-only -q | Select-String -Pattern "trk\d\d" -AllMatches | ForEach-Object { $_.Matches.Value } | Sort-Object -Unique
```

Expected: 23 IDs, `trk01` to `trk24` with no `trk19` (TRK-19 was removed from [requirements.md](requirements.md); TRK-16 covers it). Compare them with the **Traceability** table in [tasks.md](tasks.md), which also names the test file for each one.

**B3. Only the clock reads the real time** (TRK-18, tasks.md assumption A6):

```powershell
Get-ChildItem -Recurse -Include *.py src, scripts | Select-String -Pattern "datetime.now", "utcnow", "date.today", "time.time()" -SimpleMatch
```

Expected: exactly one line, `src\clock.py`: `return datetime.now(UTC)`.

**B4. The diagrams match the code.** Open [design.md](design.md) and compare:

- **Component Diagram:** every arrow is a real import or HTTP call. Ex: `simulate_driver.py` calls `GET .../tracking` on `routes/tracking.py` and `PATCH .../status` on `routes/orders.py`, and imports `next_status` from `tracking/status_flow.py`; `services/orders.py` calls `services/tracking.py` (`start_tracking`), never the other way around.
- **Status Change - Sequence Diagram:** the calls in `change_status` (`src/services/tracking.py`) happen in the drawn order: `parse_status`, `get_order_for_tracking`, `validate_transition`, `clock()`, `distance_km`, `compute_eta`, then inside `with conn:` `update_status_if` and `add_history`.
- **Status Flow - State Diagram:** the same arrows as `ALLOWED_TRANSITIONS` in `src/tracking/status_flow.py`.

**Passes when:** B1 to B3 match exactly, and every B4 comparison holds.

# Track C: Filled Task Request Template (`/spec`)

> **Origin:** Filled in by Claude (Claude Code, Claude Opus 5.5) on 2026-10-30 by running `/spec` on my `requirements.md` and `design.md`. Lines marked *(assumed)* were inferred and are mine to correct. The template itself is defined in `CLAUDE.md` ("Task request template").

```
GOAL: Plan the Track C (Live Order Tracking) build as tasks.md: 6+ ordered slices, each with the test that verifies it, traced to TRK-01..TRK-24 (TRK-19 removed; covered by TRK-16).
TYPE: docs (plan); each slice later runs as its own TYPE: slice request
MODE: build now, docs only (tasks.md); no code until each slice is approved
LEARN: off (assumed)
SLICE: n/a (this request creates the slices)
CRITERIA: TRK-01 .. TRK-24 (all; no TRK-19)
AREA / FILES: docs/tasks.md (new); slices touch src/tracking/, src/services/tracking.py, src/repository/tracking.py, src/routes/tracking.py, src/routes/orders.py, src/routes/error_handlers.py, src/services/orders.py, src/repository/orders.py, src/models.py, src/errors.py, src/schema.sql, src/seed.py, src/app.py, scripts/simulate_driver.py, tests/, README.md (from design.md, which now uses the real baseline paths)
CONTEXT: requirements.md and design.md are written and are the authority, together with the PDF. Where they conflicted with the baseline, the baseline takes priority (D1-D6, decided 2026-10-30).
MUST HAVE:
- Status flow PLACED -> PREPARING -> READY -> PICKED_UP -> DELIVERED; CANCELLED only from PLACED; everything else rejected, changing nothing (TRK-02..05)
- Status history with Clock timestamps, written in the same transaction as the status and ETA (TRK-01, TRK-08)
- Race safety by conditional update (TRK-07)
- GET /orders/{id}/tracking with history oldest first and poll_after_seconds 5 / null (TRK-06, TRK-09..12)
- ETA = change time + remaining minutes per status; haversine distance; 3 min/km rounded up; 3.0 km default; null when terminal (TRK-13..17)
- Clock read only through the injected Clock (TRK-18)
- Optional delivery_lat / delivery_lng on POST /orders, validated; without them the default distance is used (TRK-16, TRK-20)
- Driver simulator over HTTP: forward only, stops on error, nothing to do on terminal orders (TRK-21..24)
NICE TO HAVE:
- (none; stretch goals are out of scope)
OUT OF SCOPE:
- SSE, WebSockets, long polling; any UI; auth; separate cancel endpoint; refunds/payments; geocoding; road distance/traffic/GPS; learned prep times; driver assignment; notifications; editing/deleting history; history pagination; rate limiting; structured logging (requirements.md, Out of Scope)
DONE WHEN:
- docs/tasks.md has at least 6 ordered slices, each naming the tests (with TRK IDs) that verify it, a mutation check, and its files
- Every TRK criterion maps to at least one slice and test file
- Conflicts between design.md and the baseline are listed with a recommendation each
API: change existing (PATCH /orders/{id}/status rules; POST /orders optional fields; estimated_arrival_at on order responses) + new endpoint (GET /orders/{id}/tracking)
DB: new tables appended to schema.sql: restaurant_locations, order_tracking, order_status_history (+ index); no existing table changed (D6)
DEPENDENCIES: none (standard library only; ruff and httpx already approved and installed)
DECIDED ALREADY: D1 keep {"error": {code, message}}; D2 baseline error classes + one ConflictError (409); D3 baseline Clock callable + create_app(clock=...); D4 timestamps as datetime, serialized with Z; D5 plain service functions; D6 append-only schema with 1:1 tables; polling (ADR-001); ETA stored on change; coordinates optional; haversine; simulator over HTTP only; 409 for INVALID_TRANSITION / CANCEL_NOT_ALLOWED; check order UNKNOWN_STATUS -> ORDER_NOT_FOUND -> transition
OPEN QUESTIONS: none
TESTS: 36 from/to pairs; travel 0 / 3.00 / 3.01 / 4.00 km; coordinates at +-90 / +-180 and just past them; the design.md worked example in Slice 7; before/after equality for every "change nothing" case; a mutation check per slice
DELIVER: docs/tasks.md + draft AI_LOG entry
```

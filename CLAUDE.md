# CLAUDE.md: MiniDash

Context for Claude Code. Keep this file short and current. Update **Current status** whenever a slice is finished or a decision is made.

## Project

MiniDash is a small food-delivery REST API (like a tiny DoorDash) backed by SQLite. This is my **individual** CSCI-665 Software Engineering assignment ("MiniDash: Ship a Feature with an AI Pair", 20 points). The job: ship **one customer-facing feature track** end to end with an AI pair, and show that I can **specify, direct, verify, and explain** the AI-assisted work. A smaller feature I can defend line by line beats a bigger one I can't.

- **Primary baseline document:** `docs/MiniDash Assignment Midterm.pdf`. When this file and the PDF disagree, the PDF wins; tell me about the conflict.
- Single-person project: no teammates, no code owners, no review-by-others workflow.
- **Don't carry out any part of the assignment without my explicit approval.** That includes writing any `/docs` deliverable and starting any slice.

### Baseline (built 2026-10-30, AI-generated from Appendix C; `AI_LOG.md` entry 3)

Five endpoints, layered routes → services → repository → SQLite:

| Endpoint | Purpose |
|---|---|
| `GET /restaurants` | List restaurants: name, cuisine, opening hours, average prep time |
| `GET /restaurants/{id}/menu` | Menu items (id, name, price) for one restaurant |
| `POST /orders` | Place an order: restaurant, items with quantities, delivery address; returns the new order |
| `GET /orders/{id}` | One order with items, totals, status |
| `PATCH /orders/{id}/status` | Update order status (restaurant and driver tools) |

Tables (`src/schema.sql`): `restaurants (id, name, cuisine, opens_at, closes_at, avg_prep_minutes)`, `menu_items (id, restaurant_id, name, price_cents)`, `orders (id, restaurant_id, status, total_cents, address, created_at)`, `order_items (id, order_id, menu_item_id, quantity, unit_price_cents)`. 5 fictional seeded restaurants with 3 menu items each (`src/seed.py`, fixed ids). No authentication. Money is integer cents.

How the baseline works (read the code before relying on this):
- `src/app.py` `create_app(db_path, clock)` runs `schema.sql` (idempotent) and seeds on first run. `src/main.py` is the uvicorn entry point; DB file is `MINIDASH_DB` or `minidash.db` in the working folder.
- One SQLite connection per request (`routes/deps.py` `get_conn`, `check_same_thread=False` because FastAPI may open it on a different worker thread). Services own transactions with `with conn:`.
- Clock: `src/clock.py` `Clock = Callable[[], datetime]`, injected through `app.state.clock` → `routes/deps.py` `AppClock`. `orders.created_at` comes from it (ISO 8601, UTC).
- Errors: services raise `NotFoundError` (→ 404) or `InvalidRequestError` (→ 422) from `src/errors.py`; request-shape errors become 422 `VALIDATION_ERROR`. Every error body is `{"error": {"code", "message"[, "details"]}}` (`routes/error_handlers.py`).
- `OrderStatus` (`src/models.py`) already lists PLACED, PREPARING, READY, PICKED_UP, DELIVERED, CANCELLED, but `PATCH /orders/{id}/status` accepts **any** of them in any order. No transition rules, no history: that's Track C.
- Limits chosen by the AI (not from the PDF; confirm or change): 1–50 items per order, quantity 1–100, address 1–200 chars after trimming, ids 1..2^63−1 (larger ids would overflow SQLite and 500).

### Feature track: C, Live Order Tracking (chosen 2026-10-30)

- Status flow PLACED → PREPARING → READY → PICKED_UP → DELIVERED, plus CANCELLED (allowed only before PREPARING). Invalid transitions return an error and **change nothing**.
- Store a status history with timestamps and expose it at `GET /orders/{id}/tracking`.
- Return an ETA computed from the restaurant's prep time and a simple distance model, **recomputed when the status changes**.
- Live updates by polling or server-sent events, plus a small script that simulates a driver advancing an order.
- **Stretch (optional):** a simple front-end page, structured logging, or a rate limit. Earns credit only if verified and documented like the core feature. Don't start one without my go-ahead.
- Open design questions for `docs/design.md` (my decisions): polling vs. SSE, the distance model (the baseline has no restaurant or customer location), where transition rules live, history table shape, how the simulator drives the API.

## Stack

- **Decided (2026-10-30):** Python 3.11 + FastAPI + SQLite (stdlib `sqlite3`) + pytest, served by uvicorn. Linter: Ruff, default rules; `pyproject.toml` sets only `target-version = "py311"`, `line-length = 100`, and `extend-exclude = ["docs"]` (plus pytest's `testpaths`/`pythonpath`). `docs/` is excluded (my decision, 2026-10-30) because ruff would otherwise reformat the hand-aligned Python snippets in `design.md`; docs aren't code.
- **Approved dependencies** (pinned in `requirements.txt`, each checked on pypi.org): `fastapi`, `uvicorn`, `pytest`, `httpx` (needed by FastAPI's `TestClient`), `ruff`. Anything else needs my yes, after a registry check.
  - `fastapi` pulls in `opentelemetry-api` (official OpenTelemetry/CNCF package); that's expected.
  - **Use `httpx`** (my decision). pytest shows one `StarletteDeprecationWarning` suggesting `httpx2`; that's known and accepted. Don't switch to `httpx2` or silence the warning without asking.
- **Environment:** project venv at `.venv` (Python 3.11.0; `py` also has 3.10 and 3.14, don't use them). Windows 10, PowerShell. Always call tools through the venv (`.venv\Scripts\python -m ...`).

## Repo layout (matches the PDF's suggested layout)

```
docs/                 SUBMITTED, all of it: the professor sees every file used to build the project (transparency)
  requirements.md     mine: user stories, EARS criteria TRK-01..TRK-24 (no TRK-19), error codes, out of scope
  design.md           mine: components, interfaces, data changes, ETA model, Mermaid diagrams, ADR-001 (polling)
  tasks.md            9 ordered slices with tests + traceability; decisions D1-D6 (AI-drafted, entry 8)
  verification.md     manual verification guide for reviewers: setup, then one section per slice (AI-written, entry 16)
  requirements_frontend.md, design_frontend.md   mine: stretch goal (front-end page), TRK-25..48, US-12..16, ADR-002; Markdown + marked review notes by AI (entry 20)
  SpecTemplate_TrackC.md            /spec filled template for the tasks.md plan
  MiniDash Assignment Midterm.pdf   the assignment (primary baseline document). Never modify it.
  CSCI-665_Midterm_Reflection_AnthonyDominguez.pdf   mine: the reflection (deliverable 4)
  ProjectSetupSpecs.txt             my setup specs
  AssignmentRequirements_TrackC.md  Track C text copied from the PDF (my working file)
  UserStories_Candidates.md         AI-drafted candidate user stories (raw material, not the spec)
  MermaidGuide.md                   AI-written Mermaid syntax reference for design.md diagrams
  learning/           learning mode: profile.md (settings), log.md (progress)
src/
  main.py             uvicorn entry point (app = create_app())
  app.py              create_app(db_path, clock): DB init, routers, error handlers
  routes/             HTTP only: restaurants.py, orders.py, tracking.py, pages.py (GET / serves the page), deps.py (Conn, AppClock, IdPath), error_handlers.py
  static/index.html   the front-end page (Slice 10): plain HTML + JavaScript, one file, calls only the existing API
  services/           business rules: restaurants.py, orders.py, tracking.py
  repository/         all SQL, parameterized: restaurants.py, orders.py, tracking.py
  tracking/           pure Track C domain rules: status_flow.py (Slice 1), eta.py (Slice 2)
  models.py           Pydantic request/response models, OrderStatus, MAX_ID
  errors.py           NotFoundError, InvalidRequestError, ConflictError
  clock.py            Clock type, utc_now
  db.py, schema.sql   connect(), init_db(); idempotent schema (append new tables at the end); Track C tables restaurant_locations, order_tracking, order_status_history (Slice 3)
  seed.py             5 restaurants, 15 menu items, 5 restaurant locations
scripts/              simulate_driver.py: driver simulator, HTTP only (Slice 9)
tests/                conftest.py (temp DB + fixed clock per test, count_rows), test_restaurants.py, test_orders.py, test_status_flow.py, test_eta.py, test_schema.py, test_tracking_placement.py, test_order_coordinates.py, test_status_transitions.py, test_eta_updates.py, test_tracking_endpoint.py, test_simulate_driver.py, test_page.py
AI_LOG.md             AI usage log (8+ entries, Appendix B template)
run.bat               Windows quick start: uvicorn --reload on minidash.db + opens the page; `run.bat fresh` deletes the DB first (entry 23)
README.md             how to run the app and the tests; endpoint and error reference
CLAUDE.md             this file: my AI rules file. It is the project's AGENTS.md; no separate AGENTS.md
pyproject.toml        pytest + ruff settings
requirements.txt      pinned dependencies (approved list only)
.gitignore            reviewed at the first commit
.venv/                local virtual environment (never committed)
.claude/              skills and output style (see "Task request template", "Learning mode")
ExternalReferences/   LOCAL ONLY. NOT part of this project (see Rules)
```

Keep the README's endpoint and error tables in step with the code.

## Commands

```powershell
python -m venv .venv                                     # fresh setup only
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn src.main:app --reload    # run the app (creates/uses minidash.db)
.venv\Scripts\python -m pytest                           # full test suite
.venv\Scripts\python -m ruff check .                     # lint
```

## Deliverables (PDF §5) and how they map to work

| # | Deliverable | Must contain |
|---|---|---|
| 1 | Spec package in `/docs` | `requirements.md` (6+ EARS criteria), `design.md` (Mermaid diagram + one ADR naming real options), `tasks.md` (6+ slices with tests) |
| 2 | Working code + tests | Feature, passing tests, README with run/test instructions, **6+ slice commits/PRs with meaningful messages** |
| 3 | `AI_LOG.md` | 8+ entries (Appendix B). **At least two where AI output was rejected or substantially rewritten** |
| 4 | Reflection PDF (1–2 pages) | The five §7 prompts, including three specific AI defects found |
| 5 | Demo + explain-it-back | 5-minute demo; oral check where I explain code the instructor picks |

Required workflow (PDF §4): **Spec → Design → Plan and slice → Implement one slice at a time with AI → Verify → Review and explain.** The history and the log must make each step visible.

Rubric weights: Spec & design 20 · Implementation 25 · Tests & verification 20 · AI log & critical review 20 · Reflection & explain-it-back 10 · Repo hygiene 5. **Common deductions:** code I can't explain; one big commit; tests that merely repeat the implementation; unchecked dependencies; secrets in the repo; AI use missing from the log.

## Task request template

For any task: spec doc, design doc, slice, fix, tests, docs, or investigation. Ways to use it:
- `/spec`: prints this blank template to copy and fill in.
- `/spec <filled template or a one-line request>`: fills the gaps and returns a plan (`.claude/skills/spec/SKILL.md`).
- Or paste the filled template as a normal message.

(`/spec` is the task-request tool. The assignment's "Spec" step is `docs/requirements.md`; don't confuse the two.)

Only **GOAL** is required. Delete lines you don't need, or leave them blank or `?`; Claude proposes a value and marks it as an assumption.

```
GOAL:
TYPE: slice | fix | tests | docs | spec-review | design-review | refactor | investigation
MODE: plan only (default) | plan, then build after I approve | build now (small, low-risk only)
LEARN: (learning mode only; overrides it for this task) off | guided | pair | solo
SLICE: (tasks.md slice number, or n/a)
CRITERIA: (EARS criterion IDs from requirements.md this covers, e.g. R3, R4)
AREA / FILES:
CONTEXT: (why, repro steps for a bug, what I've seen)
MUST HAVE:
-
NICE TO HAVE:
-
OUT OF SCOPE:
-
DONE WHEN: (observable acceptance criteria)
-
API: none | new endpoint | change existing
DB: none | new table/column
DEPENDENCIES: none | may add <package> (verify on PyPI first)
DECIDED ALREADY:
OPEN QUESTIONS:
TESTS: (criteria to cover, boundary values, mutation check to run)
DELIVER: code only | + draft commit message | + draft AI_LOG entry | + commit (once git exists, after I approve)
```

How Claude handles a request in this template:
1. Read the relevant code and docs (`docs/requirements.md`, `docs/design.md`, `docs/tasks.md` once they exist) first. If a git repo exists, check `git status`. Report anything in the request that conflicts with the code, the docs, this file, or the PDF.
2. Restate the goal in one or two sentences and list assumptions made for blank fields.
3. Reply with a plan, in this order: **Summary** · **Requirements** (R1, R2, … from MUST HAVE, traced to EARS IDs where they exist; inferred ones marked "inferred") · **Done when** · **Steps** (ordered, each one slice/commit-sized) · **Files** (new/changed) · **API changes** · **DB changes** · **Tests** (criterion → test, boundaries, mutation check) · **Risks and ask-first items** · **Questions** (blocking ones only, each with a recommended answer).
4. Stop for approval unless MODE says build now. "Ask before you" items (dependencies, schema, API contracts, new frameworks/services, deletes, git actions, anything outside the slice) always need an explicit yes, in any mode.
5. When the work is done, report as in "When you finish a task, report".

## Learning mode

My optional mode for understanding the code as it's built, which directly prepares for the explain-it-back oral check. Files: `.claude/output-styles/learn.md` (the rules), `.claude/skills/walkthrough`, `.claude/skills/quiz`, `docs/learning/` (`profile.md` settings, `log.md` progress).
- On: `/output-style learn`. Off: `/output-style default`. For one task: the template's `LEARN:` line or "learn: <level>". Levels: guided, pair (default), solo; per-area levels are in `profile.md`.
- Steps are [read] (Claude writes and explains), [type] (I type a snippet), or [try] (I write from a description; stub marked `TODO(learn)`). Controls: next, done/check, hint, show, "you write this one".
- `/walkthrough <file|folder|slice|feature>` tours existing code. `/quiz [topic]` runs a quiz; `/quiz oral` simulates the instructor's explain-it-back check; `/quiz on|off` sets the end-of-task quiz (off by default).
- Never commit a file that contains `TODO(learn)`. Once git exists, a local pre-commit hook should block it (ask before installing it); never bypass hooks with `--no-verify`.
- AI use in learning mode still goes in `AI_LOG.md` (who wrote what is part of the honest record).

## AI usage log helper

`/ailog [slice or topic]` drafts an `AI_LOG.md` entry in the Appendix B format (`.claude/skills/ailog/SKILL.md`). Claude fills only the factual fields it witnessed; **"What I verified", "What I changed and why", and "Outcome" are mine** and stay marked for me to write.

**When I ask for a task to be logged** (decided 2026-10-30), Claude appends the entry to `AI_LOG.md` itself as soon as the task is done, instead of only drafting it in the report. My three fields stay `TODO(me)` unless I supply the text, which is then used word for word. The entry goes in that slice's commit.

## Current status (as of 2026-10-31)

**Done**
- Project setup: this `CLAUDE.md`, `.claude/` (skills `spec`, `walkthrough`, `quiz`, `ailog`; output style `learn`; `settings.local.json`), `docs/learning/profile.md` + `log.md`. Ported and adapted from `ExternalReferences/.claude` (setup reference only).
- Environment: `.venv` (Python 3.11.0) with the approved dependencies, `requirements.txt` (pinned), `pyproject.toml`, `.gitignore` (prepared for later; review before the first commit).
- **Baseline** (Appendix C, AI-generated): `src/`, `tests/`, `README.md`. Verified: 18 tests pass, `ruff check` and `ruff format --check` clean, two mutation checks caught (line total `*` → `+`; menu lookup ignoring the restaurant), live uvicorn smoke run of all five endpoints plus a 404.
- `AI_LOG.md`: entries 1–2 (setup), 3 (baseline), 4 (candidate user stories), 5 (`CLAUDE.md` update for the `docs/` move), 6 (Mermaid guide), 7 (Markdown formatting of requirements/design), 8 (`/spec` + `tasks.md`), 9 (Slice 1), 10 (Slice 2), 11 (Slice 3), 12 (Slice 4), 13 (Slice 5), 14 (Slice 6), 15 (Slice 7), 16 (verification guide), 17 (Slice 8), 18 (Slice 9), 19 (After Slice 9), 20 (front-end spec review), 21 (Slice 10), 22 (Slice 11). My `TODO(me)` fields are filled in for 10, 11, 15 and 16; still open in 1–9, 12–14 and 17–22.
- `docs/requirements.md` and `docs/design.md` (mine; Markdown formatting by AI, entry 7). `docs/tasks.md` (9 slices, AI-drafted from them, entry 8).
- `docs/UserStories_Candidates.md`: 16 AI-drafted candidate user stories (US-1…US-16), out-of-scope candidates, and one EARS example, as input for my spec (`AI_LOG.md` entry 4).

**Decided (2026-10-30):** stack and linter (see Stack); `httpx`, not `httpx2`; Track C; baseline from Appendix C; `CLAUDE.md` is the project's AGENTS.md. Git: repo initialized 2026-10-30 (see Rules). The former `LocalDocs/` contents (assignment PDF, setup specs, learning files) moved into `docs/` and are submitted, so the professor has full access to every file used in development.

**Decided (2026-10-30), D1–D6 in `docs/tasks.md`:** keep the baseline `{"error": …}` body; where `design.md` conflicted with the baseline, the baseline wins: its error classes (plus one new `ConflictError` → 409), its `Clock` callable injected through `create_app`, `datetime` timestamps serialized with `Z`, plain service functions, and an append-only `schema.sql` (new 1:1 tables `restaurant_locations` and `order_tracking` instead of new columns). `requirements.md`, `design.md`, `tasks.md`, and `SpecTemplate_TrackC.md` were updated to match.

**Slice 1 done, reviewed and approved (2026-10-30):** `src/tracking/status_flow.py`, `ConflictError` in `src/errors.py`, `tests/test_status_flow.py` (58 tests). 76 tests pass, ruff clean, two mutation checks caught. No HTTP behavior changed yet (Slice 6 wires it in). `AI_LOG.md` entry 9 (my `TODO(me)` fields open).

**Slice 2 done, approved (2026-10-30):** `src/tracking/eta.py` (`distance_km`, `travel_minutes`, `compute_eta`), `tests/test_eta.py` (16 tests). 92 tests pass, ruff clean, three mutation checks caught. No HTTP behavior changed yet. `AI_LOG.md` entry 10 (my `TODO(me)` fields open).

**Slice 3 done, committed (2026-10-30):** schema change approved by me. `src/schema.sql` (3 tables + index appended), `src/seed.py` (`RESTAURANT_LOCATIONS`), `tests/test_schema.py` (5 tests). 97 tests pass, ruff clean, two mutation checks caught. Known: a DB created before Slice 3 gets the tables but no locations (seed runs only on an empty DB); delete it to rebuild. `AI_LOG.md` entry 11.

**Slice 4 done, committed (2026-10-30):** placing an order writes the `order_tracking` row (first ETA) and the `PLACED` history entry in the same transaction, from one clock read. `POST /orders` and `GET /orders/{id}` return `estimated_arrival_at` (additive API change, planned in design.md). New `src/repository/tracking.py`, `src/services/tracking.py`, `tests/test_tracking_placement.py` (6 tests). 103 tests pass, ruff clean, three mutation checks caught. Interim until Slices 6–7: `PATCH` still accepts any status, writes no history, and leaves the placement ETA as is. `AI_LOG.md` entry 12.

**Slice 5 done, committed (2026-10-30):** optional `delivery_lat` / `delivery_lng` on `POST /orders` (additive API change, planned in design.md), checked in `services/orders.check_coordinates` (both or neither, inclusive range, NaN/Infinity rejected) → 422 `INVALID_COORDINATES`, stored in `order_tracking` and used for the ETA distance. `tests/test_order_coordinates.py` (15 tests). 118 tests pass, ruff clean, three mutation checks caught. `AI_LOG.md` entry 13.

**Slice 6 done, committed (2026-10-30):** `PATCH /orders/{id}/status` now goes through `services/tracking.change_status` (API contract change, planned in design.md): `UNKNOWN_STATUS` 422 → `ORDER_NOT_FOUND` 404 → `CANCEL_NOT_ALLOWED` / `INVALID_TRANSITION` 409 (new `ConflictError` handler); a valid change does a conditional update (`WHERE id = ? AND status = ?`, TRK-07) plus a history row in one transaction. Baseline `update_status` removed from services and repository. `tests/test_status_transitions.py` (25 tests). 143 tests pass, ruff clean, four mutation checks caught. The ETA is still not recomputed on a change (Slice 7). `AI_LOG.md` entry 14.

**Slice 7 done, committed (2026-10-30):** every applied status change recomputes the ETA (`compute_eta` for the new status, at the change time) and stores it in the same transaction; `DELIVERED` / `CANCELLED` store null; a rejected change keeps the stored ETA. `get_order_for_tracking` now also reads prep time, restaurant location and delivery coordinates; `update_status_if` writes the ETA only when the status update hit 1 row. `tests/test_eta_updates.py` (6 tests, including design.md's worked example exactly). 149 tests pass, ruff clean, three mutation checks caught. `AI_LOG.md` entry 15.

**Verification guide done, committed (2026-10-30):** `docs/verification.md` (Part A setup and tools; Slices 1–7), linked from the README. Every mutation and live check in it was run as written. `AI_LOG.md` entry 16.

**Slice 8 done, committed (2026-10-30):** new endpoint `GET /orders/{id}/tracking` (`src/routes/tracking.py`) → `services/tracking.get_tracking`: order id, status, stored ETA, history oldest first (`ORDER BY changed_at, id`), `poll_after_seconds` 5 while active / null when final (`POLL_AFTER_SECONDS`); 404 `ORDER_NOT_FOUND`. `get_order_for_tracking` now also reads the stored ETA; `list_history` added; `Tracking` / `HistoryEntry` models. `tests/test_tracking_endpoint.py` (11 tests). 160 tests pass, ruff clean, four mutation checks caught. README and `docs/verification.md` (Slice 8 section, tested as written, including a live polling client) updated. `AI_LOG.md` entry 17.

**Slice 9 done, committed (2026-10-30):** `scripts/simulate_driver.py` (`python -m scripts.simulate_driver ID [--delay S] [--base-url URL]`, standard library only): reads `GET /orders/{id}/tracking`, then one `PATCH` per `next_status()` step with `sleep(delay)` before each, printing status and ETA; never sends `CANCELLED`; API error → error code on stderr, exit 1; already final → "nothing to advance", exit 0; API unreachable → exit 1 (A5); `--delay` < 0 → usage error. `send` / `sleep` injectable (A4). `tests/test_simulate_driver.py` (11 tests). 171 tests pass, ruff clean, three mutation checks caught; live run against uvicorn reached `DELIVERED`. README and `docs/verification.md` (Slice 9 section, tested as written) updated. `AI_LOG.md` entry 18.

**All 9 slices built.**

**After Slice 9 done, committed (2026-10-30):** (1) clean-clone regression with the README commands: fresh venv (3.11.0), `pip install` from PyPI, 171 passed, ruff clean, app + simulator OK; (2) traceability: all 23 criteria (TRK-01..24, no TRK-19) cited by test names in the listed files, no `datetime.now` outside `src/clock.py`; `tasks.md` table gained TRK-03 → Slice 7 / `test_eta_updates.py` and the named TRK-18 test; (3) `design.md` diagrams synced: component diagram (simulator arrows go to the right routes; simulator imports `next_status`) and sequence diagram (`distance_km` step). `docs/verification.md` made clean-checkout ready (Python 3.11 check, commit table, Part B final checks) and run end to end in a fresh clone: 44 non-live checks and every live check matched. README intro and Python note fixed. `AI_LOG.md` entry 19.

**Decided (2026-10-30), stretch goal:** a simple front-end page (PDF stretch option); earns credit only if verified and documented like the core feature. Spec `docs/requirements_frontend.md` + `docs/design_frontend.md` (TRK-25..48, ADR-002), finalized by me.

**Slice 10 done, committed as built (2026-10-31):** `src/static/index.html`, `src/routes/pages.py` (`GET /`, `FileResponse`, out of `/docs`), `src/app.py`; `tests/test_page.py` (6: the 4 designed tests + 2 page ↔ API contract tests). 177 tests pass, ruff clean; 5 automated mutations caught. V-01..V-15 and the manual polling mutation pre-checked by the AI in headless Chrome 156 via the DevTools protocol (29/29; throwaway harness, nothing installed); my own browser record in `docs/verification.md` is still to do. Docs: `tasks.md` (Slice 10 + TRK-25..48 traceability), `verification.md` (Slice 10, counts, B2), README, planned edits to `requirements.md` and `design.md`; `design_frontend.md` gained the `tracking-order` id, the 2 contract tests, and corrected V-05/V-06/V-07/V-14 wording. Front-end spec committed separately (`1d2a280`). `AI_LOG.md` entry 21.

**Slice 11 done, verified by me and committed (2026-10-31):** my page changes: no coordinate boxes (TRK-32 rewritten); Section 3 Order Information (restaurant, order #, recorded address, item lines, the server's subtotal, total rounded to the nearest 5 cents, no tax; TRK-49, TRK-50); Section 4 tracking with unreached steps blank (TRK-36); header order-number lookup via `GET /orders/{id}` (TRK-51 to TRK-53, reversing an Out of Scope item). Decided 2026-10-31: nearest 5 cents (remainder 1-2 down, 3-4 up); page shows subtotal and rounded total, display only, server unchanged; stacked panels; Slice 10 committed as built (`aa49789`) and the spec separately (`1d2a280`). Spec amendments worded by the AI from my instructions and marked in both documents. `tests/test_page.py` now 7 (178 total); 4 automated mutations caught; AI browser pre-check 38/38 (V-01 to V-20 and both manual mutations); whole guide re-run on a clean clone: all OK. Server code untouched. `AI_LOG.md` entry 22.

**Decided (2026-10-30), git:** `.claude/` is committed, for transparency. The baseline goes in as its own first commit, then each slice as its own commit (Slice 1, Slice 2, …). Repo-local identity (set after `git init`, not `--global`): `user.name = Anthony Dominguez`, `user.email = adomin10@nyit.edu` (verified primary email on GitHub account `adomin10`; pushes use that login).

**Reflection and GitHub (2026-10-31):** my reflection PDF (deliverable 4) added to `docs/`. Private GitHub repo `adomin10/MiniDashAssignmentMidterm` created (`gh repo create`, AI-run at my request) and added as remote `origin`; nothing pushed yet. I grant my instructor access by hand.

**Decisions pending (mine; don't pick for me)**
- Review the AI-chosen baseline limits (see Baseline) and keep or change them.

**Next**
1. Review the baseline and fill in my `AI_LOG.md` fields for entries 1–5.
2. My browser record for Slices 10-11 in `docs/verification.md` (V-01 to V-20). `run.bat` (committed 2026-10-31): verified by me, including restart persistence and `fresh` (AI_LOG entry 23).
3. Push `main` to `origin` (needs my explicit approval), then grant my instructor access to the private repo by hand.

## Requirements (every change must)

- **Fit the architecture:** routes (HTTP only: parse, validate shape, map errors) → services (business rules) → repository (all SQL). No SQL in routes, no HTTP concerns in services. New feature code adds routes, services, and tables; it doesn't rewrite the baseline.
- **Validate all inputs.** Bad input returns a 4xx with a clear, stable error code in the existing `{"error": {"code", "message"}}` shape (e.g. `ORDER_NOT_FOUND`, a transition error such as `INVALID_TRANSITION`), never a 500 or a crash. Failed operations change nothing.
- **Use parameterized SQL only**; avoid N+1 queries. Multi-step state changes (status update + history row) run in one transaction.
- **Inject the clock** for anything time-dependent (history timestamps, ETAs, the simulator's pacing). Use the existing `Clock`; no direct `datetime.now()` in services.
- **Money in integer cents.**
- **No dead code**, no unrequested helpers or modules, no speculative abstractions.
- **No secrets, API keys, passwords, or personal data** in code, tests, seed data, logs, or prompts.
- Keep code simple enough that I can explain every line in the oral check.

**Out of scope (unless I approve):** authentication, payments, Tracks A and B, stretch goals, deployment.

## Rules

- **ExternalReferences/** is a different project kept only as a setup reference. Never use it for this project's design, code, docs, or decisions, never modify it, and don't cite it in deliverables. `ExternalReferences/.claude` is not used by this project.
- **Git:**
  - Repo initialized 2026-10-30 on branch `main`; first five commits: baseline, spec package, Slice 1, ruff `docs/` exclusion, Slice 2. Remote `origin` = `https://github.com/adomin10/MiniDashAssignmentMidterm` (private, created 2026-10-31). Keep it private; don't change its visibility or add collaborators.
  - One commit per slice, message says what changed **and how AI was used** (e.g. "Reject CANCELLED after PREPARING (AI-assisted; rewrote the transition table by hand)"). Don't commit unless I ask.
  - Don't push without explicit approval. Never force-push or rewrite history without asking.
- **Ask before you:**
  - add any dependency. First verify it on the official registry (PyPI): exact name, maintainer, that it's the package intended. Report the registry URL.
  - change the DB schema (new tables/columns go through the project's schema/migration file, never by hand)
  - change an existing API contract (the five baseline endpoints). Track C will change `PATCH /orders/{id}/status` (transition rules); that change is planned in `docs/design.md` first, not made ad hoc in a slice.
  - add a new framework or service
  - change anything outside the current slice
- **Never delete files, force-push, drop tables, or run destructive commands without asking.**
- **Read the relevant code before changing it. Don't guess at the schema, endpoints, or file contents.**
- Keep each change small enough to be one reviewable slice. Review the whole diff for anything outside the slice before reporting.
- **Don't outsource the judgment (PDF §6).** The spec's requirements, the ADR decision, and the reflection are my thinking. By default Claude reviews them (testability, EARS form, traceability gaps, missing boundaries, diagram vs. code drift) rather than writing them. If I ask for drafting or wording help, do it, and say so in the report so I can log it.
- **Disclose.** Every AI-assisted slice gets an `AI_LOG.md` entry and an AI-use note in its commit message. Never write or suggest anything that hides or understates AI involvement.
- Never modify `docs/MiniDash Assignment Midterm.pdf`.

## Testing

- **Traceability:** every EARS criterion has at least one test, and the test name or docstring cites the criterion ID. `tasks.md` names the test for each slice.
- **Boundaries (Track C):** every allowed transition and every disallowed one (including same-status, skipping a step, going backwards, anything out of DELIVERED or CANCELLED); CANCELLED from PLACED vs. from PREPARING and later; a rejected transition adds no history row and leaves the status unchanged; history order and timestamps from the fixed clock; ETA at each status and its recompute on change; tracking for an unknown order.
- **Tests must prove something:** expected values are hard-coded or computed independently, never by calling the code under test. Each slice gets a **mutation check** (break a constant or condition, confirm a test fails, restore it) and the result goes in the report.
- **Deterministic:** fixed injected clock, no real sleeps or wall-clock time, a fresh temporary SQLite DB per test (never the dev DB). Use the `client`, `db_path`, and `count_rows` fixtures in `tests/conftest.py`; a test that needs time to move passes its own clock to `create_app`.
- **Unit-test** services on their own; **integration-test** the HTTP → service → repository → SQLite path for each endpoint.
- **Errors:** invalid input and invalid state return the right status and error code and leave the DB unchanged (assert that).
- **Regressions:** run the full suite (baseline + feature), the linter, and a quick app smoke run, not just the new tests. The suite must pass from a clean checkout using the README's commands.
- **Manual verification guide** (my rule, 2026-10-30): every slice adds its section to `docs/verification.md` in the same commit, so external developers or reviewers can verify it on their own: what it delivers, the test command and count, values to recompute by hand, one mutation with the exact edit and expected failures, a live check where there is behavior to see, and when it passes. Every expected value in it is measured against the code before it is written down, and the commit table and test counts in Part A are kept current. Each task report also ends with step-by-step verification instructions for me.

## When you finish a task, report

1. A summary of what changed and why
2. Files changed, with a one-line note for each
3. API changes: method, path, request/response shape, error codes
4. DB changes: tables/columns touched
5. Verification: exact commands run and their results (tests, linter, app smoke run), the mutation check, and the diff review for out-of-slice changes
6. Dependencies added and their registry check (or "none")
7. Assumptions you made
8. Follow-ups and known issues, including anything I should be ready to explain
9. A draft commit message with an AI-use note
10. The `AI_LOG.md` entry (as `/ailog` would produce: my fields left for me), written to the file if I asked for logging, otherwise as a draft

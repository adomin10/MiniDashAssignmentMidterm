# AI Usage Log

One entry per significant AI interaction, using the Appendix B template from the assignment. Fields marked `TODO(me)` are mine to fill in: what I verified, what I changed, and the outcome.

---

### Entry 1

| Field | Entry |
|---|---|
| Entry # / date | 1 / Oct 23, 2026, ~3:00 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Setup (before any slice): AI rules file and Claude Code configuration |
| Prompt (verbatim or summarized) | Pointed the agent at a setup-instructions file. Summary: read the assignment PDF (the primary baseline) and a separate reference project's `CLAUDE.md` and `.claude/` folder (setup reference only, not part of this project, not to be used for design). Generate a `CLAUDE.md` tailored to the assignment, carrying over the reference's rules, testing requirements, and report format, adapted to a single-person project. Must keep: don't push without approval; never delete files, force-push, drop tables, or run destructive commands without asking; read code before changing it. Port the `.claude/` contents, keeping the `spec` skill. No git repo. Do not start any part of the assignment. |
| What the AI produced | `CLAUDE.md` (project summary from the PDF, baseline endpoints and tables, the three tracks, deliverables and rubric, task request template, rules, testing rules, end-of-task report format). `.claude/skills/spec` (kept, adapted with SLICE/CRITERIA fields), `walkthrough` and `quiz` (adapted to Python paths; `quiz` gained an unrequested `/quiz oral` mode that simulates the explain-it-back check), a new unrequested `ailog` skill that drafts entries for this log, the `learn` output style, `settings.local.json`, and `LocalDocs/learning/profile.md` + `log.md`. It flagged four open items: git timing vs. the required 6+ slice commits, `httpx` being needed by FastAPI's `TestClient` though not in Appendix C's dependency list, `AGENTS.md` vs. `CLAUDE.md` naming, and the PDF's due date matching the session date. Weakness: it wrote `settings.local.json` with Node/Jest permissions before the stack was chosen, which were later replaced (Entry 2). |
| What I verified | Read the four open items it flagged (git timing, `httpx`, `AGENTS.md` naming, due date) and the carried-over safety rules. |
| What I changed and why | No direct edits. Answered the open items in Entry 2. Kept the unrequested `ailog` and `/quiz oral` additions as study and logging aids. [confirm] |
| Outcome | Usable `CLAUDE.md` and `.claude/` setup. The wrong Node/Jest permissions were replaced in Entry 2. |

---

### Entry 2

| Field | Entry |
|---|---|
| Entry # / date | 2 / Oct 23, 2026, 3:12 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Setup: decisions and development environment |
| Prompt (verbatim or summarized) | Verbatim decisions: "1. Do not begin git yet. Git is to be initialized at time of first explicit declared commit. 2. Stack is approved as default and recommended by the project guidelines. Python is the chosen programming language. 3. Approved. 4. Chosen language is Python. Chosen linter is Ruff. Install all prerequisites as necessary. 5. Log this session." |
| What the AI produced | Checked each package on pypi.org (name, maintainer, source repo, Python support) before installing: `fastapi` 0.162.0, `uvicorn` 0.54.0, `pytest` 9.2.0, `httpx` 0.28.1, `ruff` 0.17.3. Created `.venv` with Python 3.11.0 (its own choice among the installed 3.10/3.11/3.14) and installed the pinned versions. It looked into an unexpected transitive package, `opentelemetry-api` (a declared FastAPI dependency from the official OpenTelemetry project). A smoke check ran ruff, pytest, and uvicorn, and a throwaway FastAPI app answered 200 through `TestClient`. That check surfaced a Starlette warning recommending `httpx2` over `httpx`; the AI checked `httpx2` on PyPI but did not install it, because it wasn't approved. It wrote `requirements.txt` (pinned) and a `.gitignore` for later (its own choice to exclude `LocalDocs/` and `ExternalReferences/`), updated `CLAUDE.md` (stack, commands, git rule, status), replaced the Node/Jest permissions in `settings.local.json` with venv pytest/ruff ones, and wrote this log. Left alone: the venv's outdated pip (22.3). Still open: decision 4 answered the linter question, but the `AGENTS.md` question it was numbered against is still open. |
| What I verified | Reviewed its PyPI checks (names, maintainers, source repos) and its reasoning about `opentelemetry-api`. Smoke check passed: ruff, pytest, uvicorn, `TestClient` 200. [confirm: re-ran yourself] |
| What I changed and why | None to its output. Left pip 22.3 alone. Answered `httpx` vs `httpx2` and the `AGENTS.md` question in Entry 3. |
| Outcome | Working Python 3.11 venv with pinned dependencies and Ruff. Ready for the baseline. |

---

### Entry 3

| Field | Entry |
|---|---|
| Entry # / date | 3 / Oct 23, 2026, ~3:25 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Baseline (not graded): MiniDash API generated from Appendix C |
| Prompt (verbatim or summarized) | Decisions, then the Appendix C prompt verbatim. Decisions: CLAUDE.md serves as the AGENTS.md (no separate file); use `httpx`; Track C chosen; "Generate the baseline according to Appendix C. No repository baseline was provided." Appendix C: "Create a small food-delivery REST API called MiniDash in Python with FastAPI and SQLite. Tables: restaurants (id, name, cuisine, opens_at, closes_at, avg_prep_minutes), menu_items (id, restaurant_id, name, price_cents), orders (id, restaurant_id, status, total_cents, address, created_at) and order_items. Endpoints: GET /restaurants, GET /restaurants/{id}/menu, POST /orders, GET /orders/{id}, PATCH /orders/{id}/status. Use a layered structure (routes, services, repository). Seed 5 restaurants. Add pytest tests for each endpoint and a README with run instructions. Do not add authentication or any dependency beyond fastapi, uvicorn, and pytest." |
| What the AI produced | `src/` with routes/services/repository layers, `schema.sql`, `seed.py` (5 fictional restaurants, 15 menu items), `tests/` (18 tests: every endpoint, plus 404s, invalid bodies, and checks that failed orders store nothing), `README.md`, `pyproject.toml`. Beyond the Appendix C prompt: `httpx` and `ruff` (both approved in Entry 2, but outside Appendix C's dependency list). **Unrequested design choices** to review: a JSON error format `{"error": {"code", "message"}}` with codes, including a handler that reshapes FastAPI's 422 responses; an injected clock for `created_at`; an `order_items.unit_price_cents` column that stores the price at order time; limits it invented (1–50 items, quantity 1–100, address ≤ 200 chars, ids ≤ 2^63−1 so huge ids give 422 instead of a 500); two indexes; an `OrderStatus` enum that already uses Track C's six status names (PATCH accepts any of them in any order, with no transition rules); `check_same_thread=False` on SQLite connections, justified by how FastAPI runs dependencies on worker threads (from the AI's knowledge; not tested). **Its own defects, caught by its checks:** the first draft failed `ruff check` (2 × UP017, `timezone.utc` instead of `datetime.UTC`) and `ruff format --check` (2 files); both fixed. The test helper `count_rows` builds its SQL with an f-string table name (test-only, fixed names, but not parameterized). Verification it ran: 18/18 tests pass; ruff clean; mutation checks (line total `*` → `+` failed 3 tests; menu lookup ignoring the restaurant failed 1 test; files restored and compared); live uvicorn smoke run of all five endpoints plus a 404, using a throwaway DB. One pytest warning remains (Starlette suggesting `httpx2`; accepted). |
| What I verified | Reviewed the list of unrequested design choices and the dependency deviations. Confirmed the seed data is fictional. |
| What I changed and why | No code changes. Accepted `httpx`/`ruff` (approved in Entry 2) and the Starlette `httpx2` warning. Left the test-only f-string in `count_rows` as is. [confirm] |
| Outcome | Baseline accepted as the Track C starting point. Its `OrderStatus` enum is reused in Entry 8. |

---

### Entry 4

| Field | Entry |
|---|---|
| Entry # / date | 4 / Oct 23, 2026, ~4:45 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Spec (before any slice): candidate user stories as input for `docs/requirements.md` and `docs/design.md` |
| Prompt (verbatim or summarized) | Summarized: I have never used a food-delivery app, so writing user stories is hard; I have drafted some but feel they are insufficient. "Primary Objective: Output potential User Stories for the further development and completion of the required requirements.md and design.md." Follow-up: "Output the generated candidate user stories into a separate file for easy copy-paste to the working spec and design documents." |
| What the AI produced | It read the assignment PDF and `docs/Requirements_TrackC.md`. It could not find my drafted stories (that file holds only the PDF's Track C text) and asked me to paste them for comparison. It wrote a domain primer (who moves an order through each status; what a waiting customer wants to know; ETA before and after pickup), 16 candidate stories US-1 to US-16 grouped by customer, restaurant staff, driver, and developer/demo, each with the design decision it forces. It also wrote an edge case (two updates at once), an out-of-scope list, and one EARS example (`INVALID_TRANSITION`). It flagged that the assignment files had moved from `LocalDocs/` into `docs/`. On the follow-up it saved all of this to `docs/UserStories_Candidates.md`, with a header saying the content is AI-drafted raw material, not the spec. **Content to check:** the stories go beyond the PDF in places it chose itself: US-12 (restaurant rejects an order), US-16 (support person / append-only history), the concurrency edge case, and the suggestion that either the customer or the restaurant may cancel. The PDF only says CANCELLED is "allowed only before PREPARING". The out-of-scope list is the AI's view of what real delivery apps do, not taken from the PDF. Per PDF §6, the spec is my thinking; this output is input only. |
| What I verified | Compared the stories with the PDF's Track C text. US-12, US-16, the concurrency edge case, and cancel-by-either-party go beyond the PDF. |
| What I changed and why | Used the file only as input. Wrote `requirements.md` and `design.md` myself (see Entry 7). [confirm which out-of-PDF stories you kept, if any] |
| Outcome | `docs/UserStories_Candidates.md` stays in `docs/`, labeled as AI raw material. The spec is my own. |

---

### Entry 5

| Field | Entry |
|---|---|
| Entry # / date | 5 / Oct 23, 2026, ~4:50 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Setup: `CLAUDE.md` update after moving the former `LocalDocs/` files into `docs/` |
| Prompt (verbatim or summarized) | Verbatim: "Yes, the location was intentionally moved. The intention is to allow the professor full access to all files involved in the development of this project for transparency. Update Claude.md appropriately." |
| What the AI produced | Edits to `CLAUDE.md` only: the PDF path in Project and in the "never modify the PDF" rule now points to `docs/`; the Repo layout's `docs/` entry is marked as submitted for transparency and lists every file in it (including the new `UserStories_Candidates.md` and `learning/`); the `LocalDocs/` layout line was removed; the learning mode and Current status paths now point to `docs/learning/`; Current status records the move as a decision and lists the candidates file. It found other stale `LocalDocs/` references and did not change them, since I had asked only about `CLAUDE.md`: `.gitignore` line 20, and the learning paths in `.claude/output-styles/learn.md`, `.claude/skills/quiz/SKILL.md`, and `.claude/skills/walkthrough/SKILL.md`. It advised leaving the `LocalDocs/` mentions in Entries 1–2 of this log unchanged, because they describe what was true when written. I then updated `.gitignore` and the `.claude` files by hand, without AI help. |
| What I verified | Checked its list of stale `LocalDocs/` references against the files. |
| What I changed and why | Updated `.gitignore` line 20 and the learning paths in `learn.md` and the `quiz` and `walkthrough` `SKILL.md` files by hand. Left the `LocalDocs/` mentions in Entries 1–2 unchanged because they were accurate when written. |
| Outcome | All project paths now point to `docs/`. |

---

### Entry 6

| Field | Entry |
|---|---|
| Entry # / date | 6 / Oct 23, 2026, ~5:15 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Design support (before any slice): Mermaid syntax reference for `docs/design.md` |
| Prompt (verbatim or summarized) | Verbatim: "Output a short formatting guide for creating mermaid diagram flowcharts within markdown files. Store it in docs." |
| What the AI produced | `docs/MermaidGuide.md`: the fenced `mermaid` block, flowchart directions, node shapes, link types and labels, subgraphs, decision nodes, comments and `classDef` styling, a pitfalls table (special characters in labels, the `end` keyword, `o`/`x` after a link, duplicate ids, `<br>` line breaks), a short `sequenceDiagram` example (the PDF accepts a component or a sequence diagram), and how to check a diagram (GitHub, a VS Code Mermaid extension, or the Mermaid Live Editor). It deliberately used generic boxes rather than drawing the Track C diagram, because the design is my judgment. It added the file to the `docs/` list in `CLAUDE.md`. **Not checked by the AI:** it did not render any of the example diagrams, so the syntax in the guide was not verified in a renderer. It also stated from its own knowledge, without checking, that VS Code's built-in Markdown preview does not render Mermaid without an extension. |
| What I verified | Rendered the example diagrams. The AI did not. |
| What I changed and why | None. |
| Outcome | Used as a syntax reference for the diagrams in `design.md`. |

---

### Entry 7

| Field | Entry |
|---|---|
| Entry # / date | 7 / Oct 23, 2026, ~5:50 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Spec and design (before any slice): Markdown formatting of my `docs/requirements.md` and `docs/design.md` |
| Prompt (verbatim or summarized) | Verbatim: "The required completed requirements.md and design.md have been supplied within the "\docs" folder. Add markdown formatting for ease of readability and convenience, to be marked down in the AI_LOG.md." |
| What the AI produced | Rewrote both files with Markdown structure only: headings, bold criterion IDs, inline code for statuses, endpoints, fields, and error codes, and relative links between the docs. It turned the Terms, Status Flow, User Stories, and Error Codes lists (requirements.md) and the Components Touched, ETA Model, worked example, and ADR header lists (design.md) into tables, and the error body example into a `json` block. It left the existing code and Mermaid blocks unchanged. **Content change it made:** the Error Codes list had a stray "HTTP:" label with no values, so it added an HTTP column filled from the status codes in TRK-03 to TRK-20 (409, 409, 422, 404, 422). **How it checked the wording:** it saved the originals to its scratchpad and ran a word-sequence comparison script, with Markdown symbols removed, between old and new. The only differences reported were punctuation, labels that became table headers (e.g. "Remaining minutes:", "Allowed To:", "layer"), the new HTTP values, and "Errors:" labels added in design.md's HTTP section. It changed nothing else, including the "INSERT DATE HERE" placeholders. |
| What I verified | Read its word-diff report: only punctuation, labels, and the new HTTP column differed. Checked the HTTP values against TRK-03 to TRK-20. [confirm] |
| What I changed and why | Kept the added HTTP column. The "INSERT DATE HERE" placeholders are mine to fill. [confirm] |
| Outcome | Both docs are easier to read, and the wording is unchanged. |

---

### Entry 8

| Field | Entry |
|---|---|
| Entry # / date | 8 / Oct 23, 2026, ~6:05 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions, `/spec` skill |
| Slice | Plan and slice (PDF §4 step 3): filled task template and `docs/tasks.md` |
| Prompt (verbatim or summarized) | Verbatim: "Run the /spec skill using the syncretized plans and results of "requirements.md" and "design.md" to create a completed spec template and tasks.md, with at least six slices, as outlined by the project requirements. requirements.md and design.md are the ultimate authority in conjunction with the project guidelines." |
| What the AI produced | It read requirements.md, design.md, the `/spec` skill, and the baseline code (`src/`, `tests/conftest.py`, `tests/test_orders.py`, `pyproject.toml`) before planning. **`docs/SpecTemplate_TrackC.md`:** the filled task request template, with assumed lines marked. **`docs/tasks.md`:** a path-correction table (design.md's `src/minidash/` layout mapped to the real `src/` files, as design.md itself asks); **Its own choices, to check:** reusing the baseline `OrderStatus`; treating NaN coordinates as `INVALID_COORDINATES`; testing the race with a monkeypatched stale read; making the simulator's HTTP call and `sleep` injectable; and proving TRK-18 by exact-timestamp assertions instead of a dedicated test. |
| What I verified | Checked the path-correction table against the real `src/` files and reviewed its own choices (reuse `OrderStatus`, NaN → `INVALID_COORDINATES`, monkeypatched race test, injectable HTTP/`sleep`, timestamp assertions for TRK-18). [confirm] |
| What I changed and why | N/A |
| Outcome | `docs/SpecTemplate_TrackC.md` and `docs/tasks.md` with at least six slices. Slice 1 started in Entry 9. |

---

### Entry 9

| Field | Entry |
|---|---|
| Entry # / date | 9 / Oct 30, 2026, ~6:45 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 1: Status flow rules (pure domain) |
| Prompt (verbatim or summarized) | Verbatim: "Primary Objective: Begin development of "Slice 1: Status flow rules (pure domain)." If any additional clarification is needed, or if additional materials are needed, halt and inform me." |
| What the AI produced | `src/tracking/status_flow.py` (`ALLOWED_TRANSITIONS`, `TERMINAL`, `parse_status`, `validate_transition`, `next_status`), `ConflictError` in `src/errors.py`, and `tests/test_status_flow.py` (58 tests: a hand-written 6 × 6 grid, cancel and terminal cases, unknown statuses, `next_status`). It added two tests not in tasks.md and used `# fmt: off` to keep the grid aligned. It ran two mutation checks (both caught) and a smoke run. It flagged that `ruff format --check .` fails on `docs/design.md`, and fixed a stale filename in `CLAUDE.md`. |
| What I verified | Checked the 6 × 6 transition grid against the status flow in `requirements.md`.  |
| What I changed and why | Kept the two extra tests and the `# fmt: off` grid. 'ruff format failure' is resolved by excluding docs/ from ruff. It is not necessary to include.  |
| Outcome | Slice 1 complete: status flow rules covered by passing tests. |

---

### Entry 10

| Field | Entry |
|---|---|
| Entry # / date | 10 / Oct 30, 2026, ~7:25 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 2: ETA math (pure domain) |
| Prompt (verbatim or summarized) | Verbatim: "Primary Objective: Begin development of "Slice 2: ETA math (pure domain)." |
| What the AI produced | `src/tracking/eta.py` (constants, `distance_km`, `travel_minutes`, `compute_eta`) and `tests/test_eta.py` (16 tests: travel-minute boundaries, haversine known values, default distance, ETA per status from the design.md worked example, null ETA when terminal). Before writing, it checked two floating point cases with throwaway scripts. It replaced a planned noisy test input that turned out to be exactly 3.0, and it found that antipodal points push haversine's intermediate value just over 1 but never break `asin`, so it added no clamp. It added a 60°N case and an antipodal case beyond tasks.md, with values derived independently. It ran three mutation checks (all caught) and a smoke run. |
| What I verified | Checked the constants and the per-status ETA results against the worked example in design.md. |
| What I changed and why | N/A |
| Outcome | Slice 2 complete: ETA math is covered by passing tests and ready to be wired into the API in a later slice. |

---

### Entry 11

| Field | Entry |
|---|---|
| Entry # / date | 11 / Oct 30, 2026, ~7:45 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 3: Schema and seed data |
| Prompt (verbatim or summarized) | Verbatim: "Fold the CLAUDE.md change into the Slice 3 commit. Begin development of Slice 3." |
| What the AI produced | Three tables and an index appended to `src/schema.sql` from design.md's DDL, `RESTAURANT_LOCATIONS` in `src/seed.py` (approximate Manhattan neighborhood points), and `tests/test_schema.py` (5 tests, with a positive control and message match so a foreign-key error can't pass the CHECK test). It ran two mutation checks (both caught) and a smoke run. It found that a database created before this slice gets the new tables but no locations, and flagged it instead of changing `db.py`. It updated `CLAUDE.md` for the initialized repo. |
| What I verified | Checked the new tables and index against design.md’s DDL, and that the baseline statements are unchanged. |
| What I changed and why | None. |
| Outcome | Slice 3 complete: tracking tables and seeded restaurant locations, with passing tests, committed. |

---

### Entry 12

| Field | Entry |
|---|---|
| Entry # / date | 12 / Oct 30, 2026, ~7:55 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 4: Tracking starts when an order is placed |
| Prompt (verbatim or summarized) | Verbatim (last part of a longer message that also filled in entry 11 and set the logging rule): "Afterwards, begin development of Slice 4 and log it." |
| What the AI produced | `src/repository/tracking.py` (`get_restaurant_for_eta`, `insert_tracking`, `add_history`), `src/services/tracking.py` (`start_tracking`), and changes to `place_order` (one clock read shared by `created_at` and the `PLACED` history entry; `start_tracking` called inside the existing `with conn:`), `repository/orders.get_order` (`LEFT JOIN order_tracking` for `estimated_arrival_at`), the `Order` model, `EXPECTED_ORDER` in `tests/test_orders.py`, and the README. New `tests/test_tracking_placement.py` (6 tests). Beyond tasks.md it added a second restaurant (prep 12) to the ETA test and a test with a clock that moves on every read, which proves there is one clock read. Of three mutation checks, the double clock read was caught only by that extra test. It flagged that `PATCH` responses now show the placement ETA unchanged until Slice 7, and that an order for a restaurant with no location row (only possible in a pre-Slice-3 DB) would fail with a 500. |
| What I verified | Checked the example ETA by hand: 12:00 + 20 min prep + 9 min travel at the 3.0 km default = 12:29, which matches. Verified mutation check to prove tests actually catch mistakes. Success.|
| What I changed and why | None. Accepted that PATCH stays unchanged until Slices 6–7 and that the coordinates are always None until Slice 5, both as planned in design.md and tasks.md. |
| Outcome | Slice 4 complete. Tests passed successfully. On track to begin Slice 5.|

---

### Entry 13

| Field | Entry |
|---|---|
| Entry # / date | 13 / Oct 30, 2026, ~8:20 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 5: Delivery coordinates on POST /orders |
| Prompt (verbatim or summarized) | Verbatim: "Begin development of Slice 5: Delivery coordinates on POST /orders. Output step instructions for manual verification as necessary." |
| What the AI produced | Optional `delivery_lat` / `delivery_lng` on `OrderCreate`; `check_coordinates` in `src/services/orders.py` (both or neither; inclusive -90..90 / -180..180, written as "not inside the range" so NaN is rejected), called first in `place_order`; the coordinates passed to `start_tracking`; README request example, ETA text and error table. New `tests/test_order_coordinates.py` (15 tests: half pairs, inclusive limits, just-outside values plus NaN and Infinity sent as raw JSON, ETA at the restaurant itself and 0.01° due north, with distances worked out by hand). Three mutation checks were all caught. One of them, writing the range check as "below or above", let NaN through and was caught only by the NaN test. Slice 4 was still uncommitted, so it saved a snapshot of the Slice 4 files first so the two slices can still be committed separately. |
| What I verified | Full suite: 118 passed. The 15 Slice 5 tests passed, and ruff check and format were clean. Read check_coordinates (the both-or-neither rule, and the “not inside the range” form that rejects NaN). Re-did the 0.01° north ETA by hand: 1.11 km → 4 min → 12:24, which matches the test. Rewrote the range check as “below or above” myself: the NaN test failed (1 failed, 14 passed), and 118 passed again after reverting. Live run: at the restaurant 20 min, no coordinates 29 min, half pair and out-of-range latitude both 422 INVALID_COORDINATES. The DB held only the 2 valid orders, with the right coordinates. |
| What I changed and why | None. Accepted checking coordinates before the restaurant, since the requirements don’t set an order. Kept the check in the service so the error code is INVALID_COORDINATES, not Pydantic’s VALIDATION_ERROR. |
| Outcome | Slice 5 complete and checked by hand. POST /orders accepts optional delivery coordinates that are validated, stored, and used for the ETA, and requests without coordinates behave as before. Ready to commit after Slice 4. |

---

### Entry 14

| Field | Entry |
|---|---|
| Entry # / date | 14 / Oct 30, 2026, ~8:45 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 6: Enforce transitions on PATCH /orders/{id}/status, with history |
| Prompt (verbatim or summarized) | Verbatim: "Verified and approved. Commit individuals commits for Slice 4 and Slice 5. Upon completion, carry on. Primary Objective: begin development of "Slice 6: Enforce transitions on PATCH /orders/{id}/status, with history." Output step-by-step for manual verification as necessary," |
| What the AI produced | First it committed Slice 4 (`420237c`, from a saved snapshot of the Slice 4 files) and Slice 5 (`df9e086`) separately, and checked that each commit passes on its own. For Slice 6: `change_status` in `src/services/tracking.py` (parse, then load, then validate, then one transaction holding a conditional status update and a history row; a lost race raises `INVALID_TRANSITION`), `get_order_for_tracking` and `update_status_if` in `src/repository/tracking.py` (status only for now; Slice 7 adds the ETA columns), the `ConflictError` → 409 handler, `StatusUpdate.status` changed to `str`, the route wired to `change_status`, and the baseline `update_status` removed from services and repository. Updated the baseline unknown-status test (`VALIDATION_ERROR` → `UNKNOWN_STATUS`) and the README. New `tests/test_status_transitions.py` (25 tests: every allowed move with exact clock times, 13 invalid moves each with a before/after snapshot of status, history and tracking row, cancel messages, unknown status before unknown order, 404, a stale read losing the race, and a failed history write rolling back the status). Four mutation checks were all caught. It noted that putting the history insert outside the transaction silently lost history rows. |
| What I verified | Full suite: 143 passed. The 25 Slice 6 tests passed, and ruff check and format were clean. Read change_status and confirmed the order of steps: parse, then load, then validate, then clock, then the status update and history row in one with conn: block. Confirmed the AND status = ? race guard in update_status_if. Removed the guard myself: test_trk07_stale_read_loses_the_race failed (1 failed, 24 passed), and 143 passed again after reverting. Live run: a skip, a late cancel, a same-status repeat and a move after DELIVERED were each 409 with the right code. The full flow went through. |
| What I changed and why | Accepted removing the baseline update_status, since change_status replaces it per design.md. Accepted the baseline test now expecting UNKNOWN_STATUS (TRK-05) and StatusUpdate.status being a plain str so that code can be returned. Accepted that the ETA is not recomputed on a status change until Slice 7. |
| Outcome | Slice 6 complete and checked by hand. PATCH /orders/{id}/status enforces the status flow, records history in the same transaction, and rejects a lost race with 409. |

---

### Entry 15

| Field | Entry |
|---|---|
| Entry # / date | 15 / Oct 30, 2026, ~9:00 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 7: ETA recomputed on every status change |
| Prompt (verbatim or summarized) | Verbatim: "Verified. Slice 6 accepted for commit. New objective to follow: Primary Objective: Begin development of "Slice 7: ETA recomputed on every status change." Output step-by-step instructions for manual verification as necessary." (The same message also asked for per-slice manual verification instructions; that work is logged in entry 16.) |
| What the AI produced | First it committed Slice 6 (`cb1443f`). For Slice 7: `change_status` now computes the distance and `compute_eta` for the new status at the change time, and passes the ETA (null for a final status) to `update_status_if`, which writes it to `order_tracking` only after the conditional status update hit 1 row, inside the same transaction. `get_order_for_tracking` now reads status, prep time, restaurant location and delivery coordinates in one query. It updated the Slice 6 race test's fake read so it keeps those new fields. README: an ETA-per-status table. New `tests/test_eta_updates.py` (6 tests: design.md's worked example exactly, using a delivery point 0.036° north of restaurant 1 = 4.00 km, with the distance worked out by hand; cancel clears the ETA; three rejected changes keep the stored ETA after the clock has moved; a failed history write keeps the ETA). Three mutation checks were all caught. |
| What I verified | Full suite: 149 passed. The 6 Slice 7 tests passed, and ruff check and format were clean. Compared the worked-example test with the table in design.md (12:32 → 12:37 → 12:42 → 12:43 → null). Checked the distance by hand: 0.036° north = 4.003 km → 12 min of travel. Set PICKUP_WAIT_MINUTES to 0 myself: 1 failed, 5 passed, and 149 passed again after reverting. Live check: ETAs of 32, 32, 17 and 12 min, then null on DELIVERED. A rejected change returned 409 and kept the ETA. Cancel cleared it. |
| What I changed and why | None. |
| Outcome | Slice 7 complete and checked by hand. Every allowed status change recomputes the ETA in the same transaction, final statuses clear it, and rejected changes leave it alone. |

---

### Entry 16

| Field | Entry |
|---|---|
| Entry # / date | 16 / Oct 30, 2026, ~9:25 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Project-wide: manual verification guide (not a tasks.md slice) |
| Prompt (verbatim or summarized) | Verbatim: "New amendment for overall project: Manual step-by-step instructions are to be generated for manual verifications for each slice, allowing external developers or reviewers to verify and validate the program independently with ease." |
| What the AI produced | `docs/verification.md`. Part A covers setup from a fresh clone, a table of every commit with its test count, how to check a slice at its own commit, PowerShell helpers for live checks, a database inspection snippet, and how to run and undo a mutation. Then one section per slice (1–7): what it delivers, the test command and count, values to recompute by hand, one mutation with the exact edit and expected failures, a live check, and when it passes. Before handing it over, it ran every documented mutation on a copy of the project (all 7 matched) and every live-check block extracted from the Markdown exactly as written against a fresh server. That found and fixed one real defect in its own guide: the Slice 3 snippet printed `sqlite3.Row` objects instead of values. It also linked the guide from the README and added a standing rule to `CLAUDE.md`: each slice adds its section in the same commit. |
| What I verified | Read docs/verification.md in preview as a reviewer would. Ran the guide’s A4 setup and the Slice 7 live check exactly as written, and all outputs matched. |
| What I changed and why | No changes. |
| Outcome | The project has a guide that lets reviewers verify every slice independently. |

---

### Entry 17

| Field | Entry |
|---|---|
| Entry # / date | 17 / Oct 30, 2026, ~9:35 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 8: GET /orders/{id}/tracking with polling hint |
| Prompt (verbatim or summarized) | Verbatim: "Verified. Slice 7 commits both accepted for commit. New objective to follow. Primary Objective: Begin development of "Slice 8: GET /orders/{id}/tracking with polling hint." Output step-by-step instructions for manual verification as necessary. "verification.md" is also to be updated accordingly." |
| What the AI produced | First it committed Slice 7 (`15b56c7`, from the saved Slice 7 snapshot) and the verification guide (`59800af`), and checked that each passes on its own. My filled-in fields for entries 15 and 16 were made after the snapshot, so they landed in the guide commit. For Slice 8: `src/routes/tracking.py` (`GET /orders/{id}/tracking`), `get_tracking` and `POLL_AFTER_SECONDS = 5` in `src/services/tracking.py` (null once final), `list_history` (`ORDER BY changed_at, id`) and the stored ETA added to `get_order_for_tracking` in `src/repository/tracking.py`, `Tracking` / `HistoryEntry` models, the router in `src/app.py`, and the README (endpoint row and "Track an order" example). New `tests/test_tracking_endpoint.py` (11 tests: full response body hard-coded, same-timestamp history order, history scoped to its order, poll hint for every active and final status, 404, out-of-range id). Four mutation checks were all caught. The Slice 8 section of `docs/verification.md` (a `Get-Tracking` helper, a live check, and an optional live polling client that stops by itself) was run as written, the polling client included. |
| What I verified | Full suite: 160 passed. The 11 Slice 8 tests passed, and ruff check and format were clean. Ran the guide’s Slice 8 live check as written: PLACED with 1 entry and poll_after_seconds 5, then 2 entries after PREPARING with PLACED first, then null ETA, 5 entries and null poll hint after DELIVERED. Order 999 returned 404 ORDER_NOT_FOUND. Changed the history order to ORDER BY id DESC myself: 4 failed, 7 passed, and 160 passed again after reverting. |
| What I changed and why | None. |
| Outcome | Slice 8 complete and checked by hand. GET /orders/{id}/tracking returns status, ETA, history oldest first, and a poll hint that turns null once the order is final. |

---

### Entry 18

| Field | Entry |
|---|---|
| Entry # / date | 18 / Oct 30, 2026, ~9:55 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 9: Driver simulator script |
| Prompt (verbatim or summarized) | Verbatim: "Verified. Slice 8 commit accepted for commit. New objective to follow. Primary Objective: Begin Development of "Slice 9: Driver simulator script." Output step-by-step instructions for manual verification as necessary. "verification.md" is also to be updated accordingly. After this step, prep for the steps listed in "tasks.md" under "After Slice 9." Do not commence with them yet." |
| What the AI produced | First it committed Slice 8 (`095111d`). For Slice 9: `scripts/simulate_driver.py` (standard library only: `argparse`, `urllib.request`, `json`). `run` reads the tracking endpoint, then for each `next_status()` step sleeps `--delay` and sends a `PATCH`, printing status and ETA. It stops with exit code 1 and the error code on stderr if the API returns an error, exits 0 with "nothing to advance" for a final order, and never sends `CANCELLED`. `http_sender` wraps urllib and turns HTTP errors back into their JSON body. `main` handles arguments, rejects a negative delay, and reports an unreachable API with exit code 1 (tasks.md A5). `send` and `sleep` are injectable (A4). Also an empty `scripts/__init__.py` to match `src/`, and the README "Simulate a driver" section. New `tests/test_simulate_driver.py` (11 tests against the real app through `TestClient` with a recording fake sleep: full run with exact output and call order, start from mid-flow, another tool moving the order mid-run gives 409 and an immediate stop, unknown order, final orders send nothing, never `CANCELLED`, unreachable API, negative delay). Three mutation checks were all caught. A live run against uvicorn with `--delay 1` reached `DELIVERED` in about 5.8 s, and the final-order, unknown-order and server-down runs gave exit codes 0, 1 and 1. The Slice 9 section of `docs/verification.md` was run as written. It also prepared, but did not start, the "After Slice 9" steps. |
| What I verified | Full suite: 171 passed. The 11 Slice 9 tests passed with no real waiting, and ruff check and format were clean. --help showed order_id, --delay (default 2) and --base-url. Live run with --delay 1: the order moved through all 5 statuses about one per second, ending with DELIVERED, ETA none, exit 0. Re-run on the delivered order: “nothing to advance”, exit 0. Unknown order: ORDER_NOT_FOUND, exit 1. Server stopped: “cannot reach the API”, exit 1. Deleted sleep(delay) myself: 2 failed, 9 passed, and 171 passed again after reverting. |
| What I changed and why | None. |
| Outcome | Slice 9 complete and checked by hand. The simulator moves an order forward to DELIVERED over HTTP only, never cancels, and returns the right exit codes. The guide’s Slice 9 section matches. |

---

### Entry 19

| Field | Entry |
|---|---|
| Entry # / date | 19 / Oct 30, 2026, ~10:20 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | After Slice 9 (tasks.md): regression, traceability, design sync |
| Prompt (verbatim or summarized) | Summarized: "Slice 9 commit accepted" and the objective "already defined within tasks.md under After Slice 9" (clean-checkout regression with the README commands; every `TRK-xx` in a test name, checked against the Traceability table; update the design.md diagrams if the code drifted). "Ensure verification.md is compatible with running each test on a clean checkout of the repository." Also noted that the next objective will be the stretch goal "a simple front-end page", not to be started yet. |
| What the AI produced | Committed Slice 9 (`ef11430`). **(1) Regression:** cloned the repo into a scratch folder and followed the README exactly (fresh venv on Python 3.11.0, `pip install -r requirements.txt` from PyPI with the pinned versions, then pytest and ruff): 171 passed, ruff clean; uvicorn ran and the simulator took a new order to DELIVERED; the clone stayed clean. **(2) Traceability:** parsed `pytest --collect-only -q` against the tasks.md table. All 23 criteria are cited in the listed files, none is missing, and nothing outside `src/clock.py` reads the real time. It updated the table for two gaps (TRK-03 is also tested in Slice 7's `test_eta_updates.py`; TRK-18 now has a named test). **(3) Design sync:** compared every design.md diagram and interface sketch with the code. It fixed two diagram drifts: the component diagram had the simulator's GET-tracking label on the arrow to `routes/orders.py` and lacked its import of `next_status`; the sequence diagram lacked the `distance_km` step. It reported, but did not edit, two non-diagram items in design.md. **Guide:** made `docs/verification.md` clean-checkout ready (Python 3.11 check, `py -3.11` tip, full commit table, Part B final checks) and ran the whole guide in a fresh clone with a harness that parses the guide's own commands and mutation sentences. All 44 non-live checks passed (after fixing its own harness, which first mis-flagged pytest's `====` summary banners) and every live check matched, the polling client included. Fixed the README's stale intro and its Python note. |
| What I verified | Ran the guide as a reviewer would, on a fresh clone with the updated docs copied in. All matched. Deleted review copy afterward. |
| What I changed and why | Accepted the AI’s two diagram fixes in design.md after reviewing the diff, because they correct real drift: the simulator’s arrow now points to routes/tracking.py and shows the next_status import, and the sequence diagram now has the distance_km step. |
| Outcome | Final checks done. Ready to commit and begin work on the front-end page stretch goal. |

---

### Entry 20

| Field | Entry |
|---|---|
| Entry # / date | 20 / Oct 30, 2026, ~11:05 pm |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Stretch goal (front-end page): review and Markdown formatting of my `docs/requirements_frontend.md` and `docs/design_frontend.md` (before Slice 10) |
| Prompt (verbatim or summarized) | Verbatim: "Verified. Commit full regression test. New objectives to follow. Primary objective: "requirements_frontend.md" and "design_frontend.md" have been supplied to the project. Verify and validate each file's contents within the scope of the project to ensure correctness of future development. Build in markdown formatting for ease of readability and convenience. Permission granted to add clarifying expressions or contents." |
| What the AI produced | First it committed the After Slice 9 work (`82c08b2`), leaving the two new files out of that commit. **Checks run against the code and libraries:** `GET /` today is `404 {"detail": "Not Found"}`. A throwaway app with the designed route (`FileResponse`, `include_in_schema=False`) served `text/html; charset=utf-8` on the installed Starlette 1.10.0 with no extra package, and `/` stayed out of the schema. `app.openapi()` paths match `test_trk26`'s list exactly. The seed data matches V-04. With Node 26 it checked that V8 parses the app's 6-digit fractional timestamps, that `(cents / 100).toFixed(2)` formats correctly, and that `Number("")` is `0` and `parseInt("2.5")` is `2`. It computed WCAG contrast ratios (`#FF0000` on white = 4.00:1; orange 2.0 to 2.7:1). **Formatting:** both files restructured in the style of `requirements.md` / `design.md` (headings, tables, bold IDs in two-line EARS form, inline code), my wording kept. **Additions, each marked "Review note (Claude, 2026-10-30)":** the empty-box and whole-number pitfalls (TRK-30, TRK-32); the trimmed address (TRK-34); timestamp precision (TRK-38); non-JSON `500` bodies, so `api()` must not throw on parsing (TRK-46); darker reds for contrast (TRK-48); favicon `404` and a `MINIDASH_DB` caveat for V-09; a CSS `url(//` gap in `test_trk27`; the new test total of 175. **Other content changes:** the Page Layout sketch now uses seeded restaurants and prices with the arithmetic redone; a "Covered by" column in the user stories; criteria columns added to the components, endpoints, element-id and function tables, including some ids and functions the original listed without criteria; a Layer column filled in; an intro sentence on Out of Scope; the "(front-end page)" subtitle dropped. **Mistake it made:** it rewrote both files without first saving copies, and they were not under git. It rebuilt the originals from the text it had read into the scratchpad (line counts 98 and 347 match the originals) and ran a word-sequence comparison, which showed only formatting differences and the additions above. **Then, on my decisions** (all as it recommended, except the reds): it folded the empty-box, whole-number and non-JSON-body rules into TRK-30, TRK-32, TRK-46 and the design's function table and Display Rules; set the header to `#C62828` and the error text to pure `#FF0000` (my choice; it recorded the measured 4.00:1 contrast as accepted); made `formatTime` trim the fraction to milliseconds; added `url(//` to `test_trk27`; and added an empty inline icon so there is no favicon `404`. Nine of the 13 review notes were removed or turned into plain notes; four remain (the re-check record, the sketch change, the menu reset, the trimmed address). |
| What I verified | Read both formatted docs in preview: headings, tables and Mermaid diagrams render. Searched for Review note Claude and found 7 hits in requirements_frontend.md and 6 in design_frontend.md. |
| What I changed and why | Decided on certain approaches put forth by the agent that required user deliberation. Pushed back on certain aesthetic decisions the agent recommended, as error messages should be clear and visible regardless of the rest of the program. |
| Outcome | Both front-end docs checked against the code and libraries with no conflicts. |

---

### Entry 21

| Field | Entry |
|---|---|
| Entry # / date | 21 / Oct 31, 2026, ~12:15 am |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 10: Front-end page (stretch goal) |
| Prompt (verbatim or summarized) | Verbatim: "Spec and design documents for carrying out Slice 10 have been finalized. Slice 10 is to be logged in tasks.md and approval is granted for development according to the specifications laid out in "requirements_frontend.md" and "design_frontend.md." The same verification test generation rules applied to previous slices continue to apply. As the frontend can be considered a separate module from the core program, validation and verification tests of the frontend's interaction with the core program are paramount for the final deliverables." |
| What the AI produced | It confirmed the finalized spec was unchanged since its last edit and snapshotted it so spec and slice can be committed separately. **Code:** `src/static/index.html` (one file, plain JavaScript following design_frontend.md's state, functions and polling rules: `api()` never throws, including on non-JSON bodies; empty coordinate boxes checked on their text; whole-number quantities; `setTimeout` polling with the `activeOrderId` guard; `textContent` only; header `#C62828`, error text `#FF0000`, inline `data:,` icon), `src/routes/pages.py` (`GET /`, `FileResponse`, `include_in_schema=False`), and the router in `src/app.py`. **Tests:** `tests/test_page.py`, the 4 designed tests plus 2 it added for the page ↔ core interaction: the page's `api(...)` calls must be exactly the 4 allowed endpoints and real routes, and every field the page reads must be in the real API responses. Five automated mutations were caught. **Browser pre-check:** it wrote a throwaway Node script that drives headless Chrome 156 over the DevTools protocol (Node's built-in WebSocket; nothing installed) and ran V-01 to V-15 and the manual polling mutation against a live uvicorn: 29/29. Its first run had 2 failures, both its own harness's fault: synthetic `dispatchEvent` clicks reach a disabled button where real clicks do not (fixed with trusted `Input.dispatchMouseEvent`), and Chrome served a cached `index.html` to the mutant server (fixed by disabling the cache, which also led to a reload note in V-14). **Spec corrections found by running it:** V-05's "ETA changes at each step" is not reliable at `PREPARING` (it moves only by the delay); V-06/V-07 should say "no *new* order summary"; a `tracking-order` id was needed for TRK-35. These went into design_frontend.md. **Docs:** tasks.md (Slice 10 and TRK-25..48 traceability), verification.md (Slice 10 section with exact V steps and a record table, commit table, B1 177, B2 31 ids, B4 front-end diagrams), README (page, demo, testing limit stated plainly), and the planned edits to requirements.md and design.md. The whole guide was then run literally on a clean clone: 47/47. |
| What I verified | Full testing suite: 177 passed. |
| What I changed and why | None. |
| Outcome | Slice 10 complete and checked by hand in my own browser. |

---

### Entry 22

| Field | Entry |
|---|---|
| Entry # / date | 22 / Oct 31, 2026, ~12:55 am |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Slice 11: Front-end page changes (my change request after using the Slice 10 page) |
| Prompt (verbatim or summarized) | Summarized: remove the delivery latitude / longitude boxes; calculate and present the bill from the ordered items (Ex: 3 × $12.95 + 2 × $13.50 + 1 × $6.99 = $72.84) in a new Section 3 "Order Information" (restaurant, order number, address, items, subtotal; no tax; rounded to the nearest 5 cents, "rounding up by default"), with tracking moved to Section 4 below it; replace "not reached yet" with blank space; add a header box that shows an order by id, with a small prompt for empty input or an unknown order. |
| What the AI produced | Before building, it asked four questions. I chose: nearest 5 cents (it pointed out that with whole cents "rounding up by default" never applies, since there are no exact ties); the page shows both the server's exact subtotal and the rounded total, display only; stacked panels; commit Slice 10 as built, then do this as Slice 11. It committed the front-end spec (`1d2a280`, from the snapshot of my finalized version) and Slice 10 (`aa49789`). **Spec:** it worded my instructions as amendments, each marked, to `requirements_frontend.md` (TRK-32 rewritten to "no coordinates"; TRK-34, TRK-36, TRK-44, TRK-45 amended; new TRK-49 to TRK-53; US-17 and US-18; the old "track by id" Out of Scope line struck through as reversed) and to `design_frontend.md` (diagram, endpoints, layout sketch with my $72.84 example, colors, element ids, state, functions, display rules, tests, V-04/V-06/V-07/V-12/V-15 revised, new V-16 to V-20, mutations). **Code:** `src/static/index.html` only; the server is untouched. Header lookup (`GET /orders/{id}`; digits-only check; 404 or 422 gives "Order N was not found." and changes nothing), Order Information from the server's line totals and `total_cents`, `roundToNearest5()`, no coordinate boxes, blank unreached steps. **Tests:** `tests/test_page.py` now 7 (new `test_trk32_page_never_sends_coordinates`; both contract tests extended and renamed to cite TRK-49 / TRK-51). Four mutations were caught. **Browser pre-check** (headless Chrome 156, its throwaway harness): 38/38, covering V-01 to V-20 and both manual mutations (`Math.floor` showed $72.80). **Docs:** tasks.md (Slice 11, traceability), verification.md (Slice 11 section, a note in Slice 10, counts 178, B2 34 ids), README. Re-running the whole guide on a clean clone found that Slice 10's step still said "6 passed"; it fixed that, and the re-run was all OK. |
| What I verified | Full suite: 178 passed. The 7 test_page.py tests passed. Steps not yet reached show only [ ] and the name. Lookup: a valid number switched Sections 3 and 4. Empty, abc and 999 each showed the right message and left the page unchanged.|
| What I changed and why | Answered the AI’s four questions before it built anything: nearest 5¢, since “round up by default” never applies to whole cents; show both the exact subtotal and the rounded total, display only; stack the panels; commit Slice 10 first. Separate run.bat file generated for rapid testing and iteration. |
| Outcome | Slice 11 complete and checked by hand. The page drops coordinates, shows an itemized bill rounded to the nearest 5¢ for display, adds an order lookup, and leaves the server untouched. |

---

### Entry 23

| Field | Entry |
|---|---|
| Entry # / date | 23 / Oct 31, 2026, ~1:10 am |
| Tool, model, mode | Claude Code (VS Code extension), Claude Opus 5.5 (`claude-opus-5-5`), agent mode with auto permissions |
| Slice | Tooling (not a tasks.md slice): `run.bat` quick start |
| Prompt (verbatim or summarized) | Verbatim: "Can a .bat file be created for rapid program startup for rapid testing and iteration?" Then: "Slice 11 has been verified and run. Commit its changes and create a new commit for the run.bat as recommended and then commit it as well." |
| What the AI produced | `run.bat` in the project root, with Windows line endings. It moves to its own folder, checks that `.venv` exists (if not, it prints the README setup commands and exits 1), sets `MINIDASH_DB=minidash.db` only inside the script (`setlocal`), deletes the database first when given `fresh`, opens `http://127.0.0.1:8000/` after a 3-second wait via a background PowerShell `Start-Process`, and runs `uvicorn src.main:app --reload`. README "Quick start" note, including that PowerShell needs `.\run.bat`. **Testing, stated honestly:** a copy without the browser line, run in a scratch clone, started uvicorn and answered the API, and no `MINIDASH_DB` leaked into the calling terminal. Its first test attempt failed for test reasons: `cmd` could not find the file by bare name in this environment (`NoDefaultCurrentDirectoryInExePath=1`), and the scratch clone predated the page. Its follow-up run (stop, restart with the same database, restart with `fresh`) was **blocked by the permission system** and was not done. One test server it had started stayed on port 8000; it identified it as its own from the parent process, did not work around the block, and asked me to stop it. Before this commit it checked that port 8000 was free. Also committed Slice 11 (`9f8db68`) at my request. **Mistake it made:** the README note it committed wrote `.\run.bat` through a Python string, where `\r` became a carriage-return character, so the line showed `.un.bat`. It caught this right after committing (`31dc5b3`), fixed it in a separate commit, and checked every tracked text file for stray carriage returns (none of its own; two of my own files use Windows line endings throughout). |
| What I verified | run.bat full process verified according to instructions. Ensured ports were clear and checked database persistency on a fresh run. Success. |
| What I changed and why | None. |
| Outcome | Full success. Ready for push. |

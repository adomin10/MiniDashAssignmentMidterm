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
| What I verified | Reviewed the list of unrequested design choices and the dependency deviations. Confirmed the seed data is fictional. [confirm: ran the 18 tests and ruff yourself] |
| What I changed and why | No code changes. Accepted `httpx`/`ruff` (approved in Entry 2) and the Starlette `httpx2` warning. Left the test-only f-string in `count_rows` as is. [confirm] |
| Outcome | Baseline accepted as the Track C starting point. Its `OrderStatus` enum is reused in Entry 8. |

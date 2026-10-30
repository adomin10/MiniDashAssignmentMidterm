---
name: walkthrough
description: Guided tour of existing code (a file, folder, slice, commit, or feature), in the order it runs, with snippets and explanations. Read-only.
argument-hint: "<file | folder | slice # | commit | feature name>"
disable-model-invocation: true
---

Target: $ARGUMENTS

Explain existing code so I can understand it, change it, and defend it in the explain-it-back oral check. This works whether or not the Learn output style is on. **Don't modify any code.**

1. **Find the target.** A path → read it. A slice number → read its entry in `docs/tasks.md` and the files it touched. A commit (only once a git repo exists) → `git show <sha>`. A feature name ("place an order", "release a scheduled order") → find its entry point (route) with Grep. If the target is empty or unclear, ask one question listing 2–3 likely targets.
2. Read `docs/learning/profile.md` (skip topics I already know) and `docs/learning/log.md` (connect to patterns I've seen).
3. Read everything involved before explaining anything.
4. **Overview** (3–5 lines): what it does, which EARS criteria it serves (from `docs/requirements.md`, if it exists), and the path through the layers as one line, e.g. `POST /orders → create_order route → OrderService.place() → OrderRepository.insert() → SQLite`.
5. **Stops**, in the order the code runs (not file order), at most 8 per message. Say "next" for more. Each stop:

   ```
   ### Stop 3: the service validates the lead time
   src/services/orders.py:40
   <snippet, at most ~20 lines>
   **What it does:** 1–2 sentences.
   **Why this way:** the decision behind it, or the alternative it avoids (cite the ADR if it applies).
   **Connects to:** where the data comes from and where it goes next.
   ```

6. Name the concepts as they come up (e.g. "dependency injection", "parameterized query", "transaction", "idempotent transition").
7. If you notice bugs, rule breaks (CLAUDE.md), or drift from `docs/design.md`, list them separately at the end under **Observations** without changing anything.
8. **End:** "You should be able to explain:" with 3 bullets. Offer `/quiz <same target>` or `/quiz oral`.
9. Add a line to the Sessions section of `docs/learning/log.md`: the date, `walkthrough`, the target, and the concepts covered.

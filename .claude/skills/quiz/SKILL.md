---
name: quiz
description: Quiz me on the project's code, simulate the explain-it-back oral check, or turn the end-of-task quiz in learning mode on or off.
argument-hint: "[on | off | oral | <area, file, slice, or feature>]"
disable-model-invocation: true
---

Argument: $ARGUMENTS

**`on` or `off`:** set the `quiz:` line in `docs/learning/profile.md` to that value. Reply with one line, e.g. "End-of-task quiz is on. `/quiz off` turns it off." Don't run a quiz.

**`oral`:** simulate the instructor's explain-it-back check (PDF §5, deliverable 5).
1. Pick a code region the way an instructor would: a non-trivial 5–25 line block from the feature in `src/` (business rule, transaction, error path, test). Don't tell me why you picked it.
2. Show it with `file:line` and ask me to explain it line by line: what each line does, why it's there, and what would break without it.
3. Follow up with 1–2 probing questions (an edge case, "why not X instead?", "which test proves this?", "which EARS criterion is this?").
4. Grade: solid, partial, or shaky, with the specific gaps. Repeat for `quiz_questions` regions (default 3), one at a time.
5. Log it as below, with topic `oral`.

**Anything else** (an area, file, slice, or feature; empty means "recent work"): run a quiz now.

1. Read `docs/learning/profile.md` (`quiz_questions`, default 3) and `docs/learning/log.md`.
2. Choose the material:
   - With a target, use that code.
   - Without one, use missed questions and "revisit" items from the log first, then patterns from the last few sessions.
3. Write questions grounded in the real code, citing `file:line`. Mix these kinds:
   - **Predict:** "What does `POST /orders` return for a time 44 minutes ahead, and which line decides that?"
   - **Explain why:** "Why is the clock passed in instead of read inside the service?"
   - **Spot the bug:** show a short changed snippet with one realistic mistake.
   - **What if:** "What breaks if the release step ran twice for the same order?"
4. Ask **one question at a time**. Wait for my answer, then grade it: correct, partly correct, or incorrect. Give the right answer in 1–3 sentences and point to the code.
5. At the end, give the score and 1–2 things to review.
6. Update `docs/learning/log.md`: add a Sessions line (date, `quiz`, topic, score), add missed questions to "Missed questions / revisit", and remove items I now answered correctly.

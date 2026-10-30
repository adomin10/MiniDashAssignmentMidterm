---
name: ailog
description: Draft an AI_LOG.md entry in the assignment's Appendix B format for a slice or AI interaction. Claude fills only the facts it witnessed; the verification, changes, and outcome are left for me.
argument-hint: "[slice # | topic | empty for the most recent AI-assisted work]"
disable-model-invocation: true
---

Target: $ARGUMENTS

Draft one `AI_LOG.md` entry (PDF Appendix B) for the target, or for the most recent significant AI interaction in this session if empty.

1. Read `AI_LOG.md` if it exists, to get the next entry number and match the existing format. If it doesn't exist, say so and show the entry only; don't create the file unless I ask.
2. Fill in only what you actually know from this session. Be specific and honest; don't flatter the output or soften problems.

   ```
   ### Entry <n>

   | Field | Entry |
   |---|---|
   | Entry # / date | <n> / <date, time> |
   | Tool, model, mode | Claude Code, <model>, <mode: plan / build / learn: level> |
   | Slice | <slice # and name from docs/tasks.md, or "baseline" / "setup" / "spec review"> |
   | Prompt (verbatim or summarized) | <what I asked, incl. the context, contracts, examples, and limits I gave> |
   | What the AI produced | <files, functions, tests; include anything unrequested, wrong, or risky> |
   | What I verified | TODO(me) |
   | What I changed and why | TODO(me) |
   | Outcome | TODO(me): accepted / modified, then accepted / rejected; commit message |
   ```

3. Below the entry, add **Notes for you** (not part of the entry): checks you ran and their results (tests, linter, mutation check), defects or scope creep you noticed in your own output, and anything that might qualify as a "rejected or substantially rewritten" entry or a reflection defect (PDF §5, §7). I decide what goes in the log.
4. Never fill the `TODO(me)` fields, even if asked to "finish it", unless I give you the content; then write my content, not yours.
5. Only write to `AI_LOG.md` when I say so.

---
name: spec
description: Turn a programming request into requirements and a plan using the project's Task request template. With no arguments, prints the blank template.
argument-hint: "[filled template | one-line request]"
disable-model-invocation: true
---

The template and the handling rules live in CLAUDE.md, section "Task request template". That section is the single source; don't restate it here.

Request: $ARGUMENTS

- **Request is empty:** reply with the blank template from that section, in one code block, copied exactly, followed by one line: "Fill in what you know (only GOAL is required), then send it with `/spec`." Do nothing else.
- **Request is free-form text of any length (notes, a design write-up, bullet lists, pasted text), a one-liner, or a partly filled template:** first sort its content into the template's fields: requirements into MUST HAVE / NICE TO HAVE, exclusions into OUT OF SCOPE, EARS IDs into CRITERIA, a tasks.md slice number into SLICE, and so on. Keep every point; if one fits no field, put it under CONTEXT. Then treat every missing field as blank and follow "How Claude handles a request in this template" (steps 1–5). Infer TYPE, SLICE, CRITERIA, AREA / FILES, and DONE WHEN from the code, `docs/`, and CLAUDE.md, and mark each as an assumption.
- **Request says "reformat only"** (or similar): return just the filled template, with assumptions marked, and skip the plan.
- MODE defaults to "plan only": write no code and change no files until I approve the plan.
- If the request is for an assignment deliverable whose content is my judgment (EARS criteria in `requirements.md`, the ADR decision, the reflection), plan a review or the help I asked for, not a finished draft, unless the request explicitly asks for drafting (CLAUDE.md, Rules: "Don't outsource the judgment").
- Show the filled template back (with your assumptions filled in) above the plan, so I can correct a single line and resend it.

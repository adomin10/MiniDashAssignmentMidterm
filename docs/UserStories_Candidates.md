# Track C: Candidate User Stories (AI-drafted working notes)

> **Origin:** Drafted by Claude (Claude Code, model Claude Opus 5.5) on 2026-10-30 at my request, because I have no first-hand experience with food-delivery apps. This is raw material, **not** the spec. I select, reword, or reject these stories in `docs/requirements.md` and `docs/design.md`; that use is recorded in `AI_LOG.md`.

## Domain primer: how a delivery order moves

| Status | What's happening | Who changes it |
|---|---|---|
| PLACED | Customer paid; restaurant has the order but hasn't started | Customer (by placing it) |
| PREPARING | Kitchen is cooking | Restaurant |
| READY | Food is bagged, waiting for a driver | Restaurant |
| PICKED_UP | Driver has the food and is driving to the customer | Driver |
| DELIVERED | Food handed over. Done. | Driver |
| CANCELLED | Stopped before cooking began; once food is being made, it's too late | Customer or restaurant (to decide) |

A waiting customer wants answers to four questions: *Did they get my order? What's happening now? When will it arrive? Is something stuck?*

ETA in plain terms:
- **Before pickup:** remaining prep time plus travel time.
- **After pickup:** travel time only.
- **Delivered or cancelled:** no ETA.

## Customer stories

| ID | Story | What it forces me to decide |
|---|---|---|
| US-1 | As a customer, I want to see my order's **current status** so that I know whether it's being cooked, waiting, or on its way. | What `GET /orders/{id}/tracking` returns |
| US-2 | As a customer, I want to see **when each step happened** so that I can tell if my order is stuck (e.g. READY for 25 minutes with no pickup). | History order (oldest first?), timestamp format, PLACED as the first entry |
| US-3 | As a customer, I want an **estimated arrival time** so that I can be ready at the door. | The distance model (baseline has no locations; ADR candidate) |
| US-4 | As a customer, I want the ETA to **update as my order moves forward** so that it reflects reality, not the guess made at checkout. | ETA formula per status; stored vs. computed when read |
| US-5 | As a customer, I want the tracker to clearly show when my order is **delivered or cancelled** and stop showing an ETA, so I'm not waiting for nothing. | ETA is `null` at the final statuses |
| US-6 | As a customer, I want to **see changes soon after they happen without reloading** so that I don't have to keep checking by hand. | Polling vs. SSE (ADR candidate); what "soon" means in seconds |
| US-7 | As a customer, I want to **cancel my order before the kitchen starts cooking** so that no food is made for an order I no longer want. | Who may cancel (no auth, so anyone can call PATCH) |
| US-8 | As a customer, I want to be **told I can't cancel once cooking has started** so that I understand why the cancel failed. | Error code and message |
| US-9 | As a customer who enters the wrong order number, I want a clear **"order not found"** message so that I know to check the number. | 404 `ORDER_NOT_FOUND` on the new endpoint |

## Restaurant staff stories

| ID | Story | What it forces me to decide |
|---|---|---|
| US-10 | As restaurant staff, I want to mark an order **PREPARING, then READY** so that the customer and driver know where it stands. | Allowed transitions |
| US-11 | As restaurant staff, I want the system to **block mistaken updates** (skipping a step, going backwards, setting the same status again) so that the customer's tracker never shows something false. | `INVALID_TRANSITION`; a failed update changes nothing and adds no history row |
| US-12 | As restaurant staff, I want to **reject an order I can't fill** (e.g. an ingredient is out) as long as I haven't started it. | Whether this is the same CANCELLED path as US-7 |

## Driver stories

| ID | Story | What it forces me to decide |
|---|---|---|
| US-13 | As a driver, I want to mark an order **PICKED_UP when I collect it and DELIVERED when I hand it over** so that the customer sees it's on the way, then arrived. | Allowed transitions |
| US-14 | As a driver, I want to be **stopped from marking an order picked up before it's READY** so that I don't leave without the food. | Same rule as US-11, from the driver's side |

## Developer / demo stories

| ID | Story | What it forces me to decide |
|---|---|---|
| US-15 | As the developer giving the demo, I want a **script that plays restaurant and driver**, moving a real order through every step with a pause between steps, so that I can show live tracking without typing each request. | Simulator calls the HTTP API or the service layer; pacing; which order it uses |
| US-16 | As a support person handling a "my food was late" complaint, I want a **permanent, time-stamped record of every status change** so that I can check what really happened. | History is append-only, never edited (gives US-2 a second reason) |

## Optional edge cases (a story or an out-of-scope line)

- **Two updates at the same moment**, e.g. staff presses READY while the customer cancels. Exactly one should succeed.

## Out-of-scope candidates

- Live map or GPS location for the driver
- Push notifications, SMS, or email alerts
- Assigning or dispatching drivers; multiple drivers
- Checking who is allowed to change a status (no authentication; anyone can call PATCH)
- Refunds or payments on cancellation
- Changing an order after it's placed
- Ratings, tips, contacting the driver
- Tracks A and B

## From story to EARS: one example of the shape

```
IF a status update would skip a step, go backwards, or leave DELIVERED or CANCELLED,
    THEN THE SYSTEM SHALL reject it with error INVALID_TRANSITION
    and leave the order's status and history unchanged.
```

US-7/US-8, US-11, and US-3 through US-5 alone yield more than the six EARS criteria the PDF requires.

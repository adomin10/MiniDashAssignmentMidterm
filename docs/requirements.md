# MiniDash - Track C: Live Order Tracking

## requirements.md

## Overview

- Live Order Tracking is to let a customer follow a MiniDash order from the moment it is placed to the moment it is delivered. The customer can see the current status of the order, every status the order has been through and when, and an estimated arrival time that updates as the order moves along.
- This feature is built on top of the MiniDash baseline (Python, FastAPI, SQLite, layered routes / services / repository) and its five existing endpoints. It adds one new endpoint, changes the behavior of one existing endpoint, and adds small optional fields to two others. Nothing else in the baseline is to be changed. (The stretch-goal front-end page later adds `GET /`, which serves the page; see [requirements_frontend.md](requirements_frontend.md).)
- Live updates are provided by polling. The reasoning behind that choice is recorded in ADR-001 in [design.md](design.md).
- A small script is to be provided that simulates a driver advancing an order through the status flow, for testing and for the demo.

> **Note:** All acceptance criteria are written in EARS style. Every criterion has an ID (Ex: `TRK-03`). These IDs are to be referenced in [tasks.md](tasks.md) and in the test names so that every criterion can be traced to the slice that builds it and the test that verifies it.

## Terms

| Term | Definition |
|---|---|
| **Order status** | One of `PLACED`, `PREPARING`, `READY`, `PICKED_UP`, `DELIVERED`, `CANCELLED`. |
| **Terminal status** | `DELIVERED` or `CANCELLED`. An order in a terminal status can never change status again. |
| **Transition** | A change from one status to another, Ex: `PLACED -> PREPARING`. |
| **Status history** | The list of every status an order has been in, each with the timestamp it was entered. One entry per status change. Entries are never edited or deleted. |
| **ETA** | The estimated arrival time of the order (`estimated_arrival_at`). It is a timestamp, not a number of minutes. |
| **Clock** | The injected source of the current time. The system never reads the real time directly. |
| **Status tools** | The restaurant and driver tools that already call `PATCH /orders/{id}/status` in the baseline. For this assignment the driver simulator script stands in for both. |

## The Status Flow

The following transitions are the **ONLY** transitions allowed. Anything not in this list is invalid.

| From | Allowed To |
|---|---|
| `PLACED` | `PREPARING`, `CANCELLED` |
| `PREPARING` | `READY` |
| `READY` | `PICKED_UP` |
| `PICKED_UP` | `DELIVERED` |
| `DELIVERED` | (none - terminal) |
| `CANCELLED` | (none - terminal) |

- `CANCELLED` is only allowed before `PREPARING`, which means it is only allowed from `PLACED`. Once the kitchen has started on an order it can no longer be cancelled.
- Staying in the same status (Ex: `READY -> READY`) is not a transition and is invalid.
- Skipping a status (Ex: `PLACED -> READY`) is invalid.
- Going backwards (Ex: `PICKED_UP -> READY`) is invalid.

## User Stories

| ID | Title | Story | Covered by |
|---|---|---|---|
| **US-1** | Follow my order | As a customer, I want to see what status my order is in and what it has been through, so that I know my order is actually moving and I am not left guessing. | |
| **US-2** | Know when it arrives | As a customer, I want an estimated arrival time that updates as my order moves along, so that I can plan around when my food will get to me. | |
| **US-3** | Get updates without asking | As a customer, I want the tracking information to refresh on its own while my order is in progress, so that I do not have to keep reloading the page. | |
| **US-4** | Cancel before cooking | As a customer, I want to be able to cancel my order before the restaurant starts preparing it, so that I am not charged for food that has not been started. | |
| **US-5** | Only valid status changes | As a restaurant or driver using the status tools, I want the system to reject status changes that make no sense, so that a mistake on my end cannot put an order into a broken state. | |
| **US-6** | Simulate a driver | As a developer, I want a script that walks an order through the delivery process, so that I can test and demo tracking without a real restaurant or driver. | |
| **US-7** | See when each step happened | As a customer, I want to see when each step happened, so that I can tell if my order is stuck (Ex: `READY` for 25 minutes with no pickup). | TRK-01, TRK-09, TRK-10 |
| **US-8** | Know why I can't cancel | As a customer, I want to be told I can't cancel once cooking has started, so that I understand why the cancel failed. | TRK-04 |
| **US-9** | Mark kitchen progress | As restaurant staff, I want to mark an order `PREPARING`, then `READY`, so that the customer and driver know where it stands. | TRK-02 |
| **US-10** | Block mistaken updates | As restaurant staff, I want the system to block mistaken updates (skipping a step, going backwards, setting the same status again), so that the customer's tracker never shows something false. | TRK-03 |
| **US-11** | No pickup before READY | As a driver, I want to be stopped from marking an order picked up before it's `READY`, so that I don't leave without the food. | TRK-03 (same rule as US-10, from the driver's side) |

## Acceptance Criteria

### Status flow (US-4, US-5, US-8, US-9, US-10, US-11)

**TRK-01:** WHEN a customer places an order through `POST /orders`,
THE SYSTEM SHALL create the order in status `PLACED` and record exactly one status history entry of `PLACED`, timestamped with the current Clock time.

**TRK-02:** WHEN a status tool sends `PATCH /orders/{id}/status` with a transition listed in the status flow list,
THE SYSTEM SHALL change the order to the new status, append exactly one status history entry with the new status and the current Clock time, and return `200` with the updated order.

**TRK-03:** IF a status tool sends `PATCH /orders/{id}/status` with a transition that is not in the status flow list (same status, skipped status, backwards, or out of a terminal status; Ex: a driver sending `PICKED_UP` while the order is still `PLACED` or `PREPARING`),
THEN THE SYSTEM SHALL return `409` with error code `INVALID_TRANSITION`, and SHALL leave the order's status, status history, and ETA unchanged. No history entry is added for a rejected update.

**TRK-04:** IF a status tool or customer requests `CANCELLED` for an order that is in `PREPARING`, `READY`, or `PICKED_UP`,
THEN THE SYSTEM SHALL return `409` with error code `CANCEL_NOT_ALLOWED` and a message that names the order's current status and says the order can no longer be cancelled because the restaurant has started on it, and SHALL leave the order's status, status history, and ETA unchanged.

**TRK-05:** IF `PATCH /orders/{id}/status` names a status that is not one of the six order statuses (Ex: `"SHIPPED"`, `"placed"`, `""`),
THEN THE SYSTEM SHALL return `422` with error code `UNKNOWN_STATUS` and change nothing.

**TRK-06:** IF `PATCH /orders/{id}/status` or `GET /orders/{id}/tracking` names an order id that does not exist,
THEN THE SYSTEM SHALL return `404` with error code `ORDER_NOT_FOUND`.

**TRK-07:** IF two status changes for the same order are attempted at the same time from the same starting status,
THEN THE SYSTEM SHALL apply at most one of them, and SHALL return `409` with error code `INVALID_TRANSITION` for the other.

**TRK-08:** WHEN a status change is applied,
THE SYSTEM SHALL update the status, append the history entry, and update the ETA together in one database transaction, so that either all three change or none of them do.

### Tracking endpoint and live updates (US-1, US-3, US-7)

**TRK-09:** WHEN a customer sends `GET /orders/{id}/tracking`,
THE SYSTEM SHALL return `200` with the order id, the current status, the current ETA, the full status history, and a polling hint (`poll_after_seconds`).

**TRK-10:** THE SYSTEM SHALL return the status history oldest first, with every entry containing its status and its timestamp in ISO 8601 UTC format, written the same way as the baseline's `created_at` (Ex: `2026-10-30T16:05:00Z`). Entries with the same timestamp are returned in the order they were recorded. The first entry is always `PLACED`.

**TRK-11:** WHILE an order is not in a terminal status,
THE SYSTEM SHALL return `poll_after_seconds` as `5` on the tracking endpoint.

**TRK-12:** WHILE an order is in a terminal status,
THE SYSTEM SHALL return `poll_after_seconds` as `null`, telling the client to stop polling.

### Estimated arrival time (US-2)

**TRK-13:** WHEN an order is placed, and every time its status changes,
THE SYSTEM SHALL recompute the ETA as the time of that status change plus the remaining minutes for the new status, using the ETA rules in [design.md](design.md), and store it on the order.

**TRK-14:** THE SYSTEM SHALL compute travel minutes as the delivery distance in km (rounded to 2 decimal places) multiplied by 3 and rounded up to the next whole minute, which models a 20 km/h average driving speed. Ex: 4.00 km = 12 minutes, 3.01 km = 10 minutes, 0 km = 0 minutes.

**TRK-15:** THE SYSTEM SHALL compute the delivery distance as the straight-line (great-circle, haversine) distance in km between the restaurant's coordinates and the order's delivery coordinates.

**TRK-16:** IF an order was placed without delivery coordinates,
THEN THE SYSTEM SHALL use a default delivery distance of 3.0 km (9 travel minutes).

**TRK-17:** WHEN an order enters `DELIVERED` or `CANCELLED`,
THE SYSTEM SHALL set the ETA to `null`.

**TRK-18:** THE SYSTEM SHALL read the current time only through the injected Clock, so that every time-dependent test can run against a fixed time instead of the real one.

### Delivery coordinates on orders (US-2)

**TRK-20:** IF a customer places an order with only one of `delivery_lat` / `delivery_lng`, or with a latitude outside -90 to 90 or a longitude outside -180 to 180,
THEN THE SYSTEM SHALL return `422` with error code `INVALID_COORDINATES` and SHALL NOT create the order.

### Driver simulator (US-6)

**TRK-21:** WHEN the driver simulator is run with an order id,
THE SCRIPT SHALL read the order's current status from the tracking endpoint and advance it one step at a time along the status flow until it reaches `DELIVERED`, waiting `--delay` seconds before each step and printing each new status and ETA.

**TRK-22:** IF the API returns an error on any step,
THEN THE SCRIPT SHALL stop immediately, print the error code, and exit with a non-zero exit code.

**TRK-23:** IF the order is already `DELIVERED` or `CANCELLED` when the simulator starts,
THEN THE SCRIPT SHALL print that there is nothing to advance, send no status changes, and exit with code `0`.

**TRK-24:** THE SCRIPT SHALL never send `CANCELLED`. It only moves an order forward.

## Error Codes

All new errors use the baseline's body shape, the same as every existing endpoint:

```json
{ "error": { "code": "INVALID_TRANSITION", "message": "Cannot move order 7 from READY to PLACED." } }
```

| Code | HTTP | When | Criteria |
|---|---|---|---|
| `INVALID_TRANSITION` | 409 | Transition not in the status flow list, or lost a race | TRK-03, TRK-07 |
| `CANCEL_NOT_ALLOWED` | 409 | `CANCELLED` requested on `PREPARING` or later | TRK-04 |
| `UNKNOWN_STATUS` | 422 | Status value is not one of the six statuses | TRK-05 |
| `ORDER_NOT_FOUND` | 404 | Order id does not exist | TRK-06 |
| `INVALID_COORDINATES` | 422 | Half a coordinate pair, or a value out of range | TRK-20 |

- The `CANCEL_NOT_ALLOWED` message is meant to be shown to the customer as-is. Ex: *"Order 7 can no longer be cancelled. The restaurant has already started on it (current status: PREPARING)."*
- `CANCELLED` requested on a `DELIVERED` or already `CANCELLED` order is `INVALID_TRANSITION`, not `CANCEL_NOT_ALLOWED`, since those orders are terminal and nothing at all is allowed out of them.
- Checks happen in this order: `UNKNOWN_STATUS`, then `ORDER_NOT_FOUND`, then `CANCEL_NOT_ALLOWED` / `INVALID_TRANSITION`.

## Out of Scope

The following are **NOT** part of this feature and are not to be built, even partially:

- Server-sent events, WebSockets, and long polling. Live updates are polling only (see ADR-001).
- Any front-end page or UI, as part of this core feature. The tracking endpoint is the customer-facing surface. A front-end page was later added as the optional stretch goal; see [requirements_frontend.md](requirements_frontend.md).
- Authentication and authorization. The baseline has none, so anyone can call `PATCH /orders/{id}/status` or read any order's tracking. Locking that down is a separate feature.
- A separate customer cancel endpoint. Cancelling goes through the existing `PATCH /orders/{id}/status` with `CANCELLED`.
- Refunds, payments, or anything that happens to money when an order is cancelled.
- Geocoding the delivery address text into coordinates. Coordinates are only used if the client sends them.
- Real road distance, traffic, weather, or driver GPS location. The distance model is straight-line only.
- Learning or adjusting prep time from past orders. The restaurant's `avg_prep_minutes` is used as-is.
- Driver assignment, multiple drivers, or driver accounts.
- Push notifications, emails, or texts when the status changes.
- Editing or deleting status history entries.
- Pagination of the status history. An order has at most 5 entries.
- Rate limiting and structured logging.

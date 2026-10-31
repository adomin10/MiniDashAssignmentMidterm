# MiniDash - Track C: Live Order Tracking (Stretch Goal: Front-End Page)

## requirements_frontend.md

## Overview

- The assignment lists "a simple front-end page" as an optional stretch goal. Stretch work only earns credit if it is verified and documented like the core feature, so the page gets its own requirements, design, slice, and tests like the core project.
- The page is one customer-facing web page that runs the whole Track C flow in a browser: pick a restaurant, build an order from its menu, place it, and watch it move through the status flow with a live ETA.
- The page is a client of the existing API only. It calls endpoints that already exist and does not change any of them. The only server change is one new route, `GET /`, which serves the page itself.
- The page polls `GET /orders/{id}/tracking` using the `poll_after_seconds` hint. It is the client side of ADR-001 in [design.md](design.md).
- The page never changes an order's status. The driver simulator script stays the stand-in for the restaurant and driver tools, and it is what moves the order along during the demo.
- Main color palette is to be red and white, with orange accents (TRK-48).

> **Note:** Criteria continue the TRK numbering from [requirements.md](requirements.md) (`TRK-25` onward), and the user stories continue from US-11, so the traceability in [tasks.md](tasks.md) stays as one list. These US-12 to US-16 are not the stories with the same ids in `UserStories_Candidates.md`, which is AI-drafted raw material, not the spec. Criteria marked *(manual)* are checked by hand using the steps in [verification.md](verification.md) (see Testing Approach in [design_frontend.md](design_frontend.md)).

## User Stories

| ID | Title | Story | Covered by |
|---|---|---|---|
| **US-12** | Browse restaurants | As a customer, I want to see the restaurants with their cuisine, hours, and prep time, so that I can pick where to order from. | TRK-28, TRK-29 |
| **US-13** | Build an order | As a customer, I want to pick items and quantities from a menu and enter my address, so that I can place an order without writing JSON by hand. | TRK-29 to TRK-34 |
| **US-14** | Watch my order | As a customer, I want the page to show my order's status, history, and ETA right after I place it and keep them current on their own, so that I can follow the order without reloading. | TRK-35 to TRK-44 |
| **US-15** | Understand errors | As a customer, I want a failed request to tell me what went wrong, so that I can fix my input instead of guessing. | TRK-45 to TRK-47 |
| **US-16** | Demo the feature | As a developer, I want one page that shows the whole Track C feature, so that I can demo it in a few minutes alongside the driver simulator. | TRK-25 to TRK-27, TRK-48 |

## Acceptance Criteria

### Serving the page (US-16)

**TRK-25:** WHEN a browser sends `GET /`,
THE SYSTEM SHALL return `200` with the page as `text/html`.

**TRK-26:** THE SYSTEM SHALL leave every existing endpoint's path, request body, response body, and status codes unchanged. `GET /` is the only new route, and it does not appear in the API schema at `/docs`.

**TRK-27:** THE PAGE SHALL load no outside resources (no CDN scripts, stylesheets, fonts, or images) and SHALL call only the API on the same origin it was served from.

### Restaurants and menu (US-12, US-13)

**TRK-28:** WHEN the page loads,
THE PAGE SHALL call `GET /restaurants` and list every restaurant returned, each with its name, cuisine, opening hours, and average prep time. *(manual)*

**TRK-29:** WHEN the customer selects a restaurant,
THE PAGE SHALL call `GET /restaurants/{id}/menu` and list every menu item with its name, its price in dollars (`price_cents / 100`, 2 decimal places, Ex: `850` -> `$8.50`), and a quantity box starting at `0`. *(manual)*

> **Review note (Claude, 2026-10-30):** Selecting another restaurant replaces the menu list, so every quantity box starts again at `0`. Menu items belong to one restaurant, and the server rejects an item from another restaurant with `INVALID_MENU_ITEM`.

### Placing an order (US-13)

**TRK-30:** WHEN the customer presses **Place order**,
THE PAGE SHALL send `POST /orders` with the selected restaurant, every menu item whose quantity is a whole number of 1 or more, and the delivery address. A quantity that is not a whole number is left out, never rounded (Ex: `2.5` is not sent as `2`). A quantity above the server's limit of 100 is still sent, and the server's `422 VALIDATION_ERROR` is shown (TRK-45). *(manual)*

**TRK-31:** IF no menu item has a quantity of 1 or more when **Place order** is pressed,
THEN THE PAGE SHALL show a message asking for at least one item and SHALL NOT send `POST /orders`. *(manual)*

**TRK-32:** WHEN **Place order** is pressed with both coordinate boxes empty,
THE PAGE SHALL leave `delivery_lat` and `delivery_lng` out of the request.
WHEN either box has a value,
THE PAGE SHALL send what was entered and leave the pairing and range checks to the server (TRK-20). Ex: only latitude filled -> the request is sent and the server's `422 INVALID_COORDINATES` is shown. A box whose text the browser cannot read as a number (Ex: `"abc"`) counts as empty. Whether a box is empty is decided on its text, before any conversion to a number, so an empty box is never sent as `0`. *(manual)*

**TRK-33:** WHILE a `POST /orders` request is waiting for a response,
THE PAGE SHALL keep **Place order** disabled, so that one press places at most one order. *(manual)*

**TRK-34:** WHEN `POST /orders` returns `201`,
THE PAGE SHALL show the new order's id, its total in dollars (from `total_cents` in the response), and its delivery address, and SHALL start tracking that order (TRK-35). *(manual)*

> **Review note (Claude, 2026-10-30):** The address shown is the one in the `201` response, which the server has trimmed of leading and trailing spaces (`OrderCreate.address` in `src/models.py`), not the raw text typed.

### Tracking (US-14)

**TRK-35:** WHEN tracking starts for an order,
THE PAGE SHALL call `GET /orders/{id}/tracking` right away and show the order id, the current status, the ETA, and the status history. *(manual)*

**TRK-36:** WHILE the order is not `CANCELLED`,
THE PAGE SHALL show the five steps `PLACED`, `PREPARING`, `READY`, `PICKED_UP`, `DELIVERED` in that order, with every step that appears in the history marked as reached and showing the time it was reached, and every other step shown as not reached yet. *(manual)*

**TRK-37:** IF the order's status is `CANCELLED`,
THEN THE PAGE SHALL show the history as returned (`PLACED`, then `CANCELLED`, each with its time) in place of the five steps, and say that the order was cancelled. *(manual)*

**TRK-38:** THE PAGE SHALL show every timestamp from the API (`changed_at` and `estimated_arrival_at`) converted to local time, and SHALL show the ETA to the minute, taken from `estimated_arrival_at` as returned. The page never computes or adjusts an ETA itself. *(manual)*

**TRK-39:** WHILE `estimated_arrival_at` is `null`,
THE PAGE SHALL show the word **Delivered** or **Cancelled** in place of an ETA time, matching the order's status. *(manual)*

### Polling (US-14)

**TRK-40:** WHEN a tracking response has `poll_after_seconds` set to a number,
THE PAGE SHALL request tracking again after that many seconds, with never more than one tracking request waiting at a time. *(manual)*

**TRK-41:** WHEN a tracking response has `poll_after_seconds` set to `null`,
THE PAGE SHALL stop polling and show that tracking has ended. *(manual)*

**TRK-42:** IF a tracking request ends in a network failure,
THEN THE PAGE SHALL show a connection message, keep the last good tracking data on screen, and try again after the last `poll_after_seconds` it received (5 seconds if none has been received yet). *(manual)*

**TRK-43:** IF a tracking request returns an error response,
THEN THE PAGE SHALL stop polling and show the error as described in TRK-45 and TRK-46. *(manual)*

**TRK-44:** WHEN a new order is placed while another order is being tracked,
THE PAGE SHALL stop tracking the old order, and SHALL ignore any tracking response for the old order that arrives afterward. *(manual)*

### Errors and safe display (US-15)

**TRK-45:** IF any API request returns an error body,
THEN THE PAGE SHALL show its code and message as returned. Ex: `"INVALID_COORDINATES: "` followed by the server's message. Ex: an empty address -> `"VALIDATION_ERROR: The request body or parameters are invalid."` (the baseline wraps FastAPI's own request validation errors in the error body). *(manual)*

**TRK-46:** IF an API request returns an error response that is not an error body (Ex: `404 {"detail": "Not Found"}` for a path no route answers, or a `500`), or ends in a network failure,
THEN THE PAGE SHALL show the HTTP status and a short general message (Ex: `"HTTP 404: The request was rejected."`) or `"Could not reach the server."` instead of failing silently. A response whose body is not JSON at all (Ex: the plain-text body of a `500`) is handled the same way. *(manual)*

**TRK-47:** THE PAGE SHALL put every value that comes from the API or from the customer's input on screen as plain text, never as HTML, so that a restaurant name, menu item, address, or error message cannot inject markup or script.

### Look and feel (US-16)

**TRK-48:** THE PAGE SHALL use a red and white main palette with orange accents: a red header with white text, a white body with black text, orange used for borders and trims only (never for text), and red error text. *(manual)*

> **Note:** The exact shades are set in [design_frontend.md](design_frontend.md#colors-trk-48): header `#C62828`, error text `#FF0000` (decided 2026-10-30).

## Error Codes

- No new error codes. The page only shows the existing ones from [requirements.md](requirements.md) (including the baseline's `VALIDATION_ERROR`), plus the general messages in TRK-46.
- `GET /` has no error responses of its own.

## Out of Scope

The following are **NOT** part of the front-end page and are not to be built, even partially:

- Any button or control that changes an order's status. The driver simulator and `PATCH /orders/{id}/status` in `/docs` stay the status tools.
- A "track an order by id" box. Declined; the demo flows from placing an order on the page.
- Automated tests of the page's JavaScript and browser automation (Ex: Playwright). Declined; the page's behavior is checked by hand.
- Authentication, payments, a mobile-specific layout, and any change to an existing endpoint, service, repository, schema, or seed data.

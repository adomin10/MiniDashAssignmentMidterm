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

> **Amendment (2026-10-31, Slice 11):** After using the page, I changed it: the delivery coordinate boxes are removed (TRK-32), the order details move into a Section 3 **Order Information** panel with the bill (TRK-34, TRK-49, TRK-50), tracking becomes Section 4 and leaves unreached steps blank (TRK-36), and a small order-number lookup box is added to the header (TRK-51 to TRK-53; this reverses an earlier Out of Scope decision). Criteria marked "amended" or new were worded by Claude from my instructions; see `AI_LOG.md`.

## User Stories

| ID | Title | Story | Covered by |
|---|---|---|---|
| **US-12** | Browse restaurants | As a customer, I want to see the restaurants with their cuisine, hours, and prep time, so that I can pick where to order from. | TRK-28, TRK-29 |
| **US-13** | Build an order | As a customer, I want to pick items and quantities from a menu and enter my address, so that I can place an order without writing JSON by hand. | TRK-29 to TRK-34 |
| **US-14** | Watch my order | As a customer, I want the page to show my order's status, history, and ETA right after I place it and keep them current on their own, so that I can follow the order without reloading. | TRK-35 to TRK-44 |
| **US-15** | Understand errors | As a customer, I want a failed request to tell me what went wrong, so that I can fix my input instead of guessing. | TRK-45 to TRK-47 |
| **US-16** | Demo the feature | As a developer, I want one page that shows the whole Track C feature, so that I can demo it in a few minutes alongside the driver simulator. | TRK-25 to TRK-27, TRK-48 |
| **US-17** | Check my bill *(new, Slice 11)* | As a customer, I want to see where I ordered from, what I ordered, where it is going, and what it costs, so that I can confirm the order is right. | TRK-34, TRK-49, TRK-50 |
| **US-18** | Look up an order *(new, Slice 11)* | As a customer, I want to type an order number and see that order, so that I can check on an order after reloading or leaving the page. | TRK-51 to TRK-53 |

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

**TRK-32:** *(amended 2026-10-31, Slice 11)* THE PAGE SHALL offer no delivery coordinate boxes and SHALL NOT send `delivery_lat` or `delivery_lng`, so every order placed from the page uses the default distance of 3.0 km (TRK-16). Coordinates remain an API feature (TRK-20) for other clients.

> **Note:** Few customers know the exact latitude and longitude of their door, so the boxes were awkward on a customer-facing page. The earlier version of this criterion (boxes optional, sent as entered) is in the git history.

**TRK-33:** WHILE a `POST /orders` request is waiting for a response,
THE PAGE SHALL keep **Place order** disabled, so that one press places at most one order. *(manual)*

**TRK-34:** *(amended 2026-10-31, Slice 11)* WHEN `POST /orders` returns `201`,
THE PAGE SHALL show the new order in the **Order Information** panel (TRK-49) and SHALL start tracking that order (TRK-35). *(manual)*

> **Review note (Claude, 2026-10-30):** The address shown is the one in the `201` response, which the server has trimmed of leading and trailing spaces (`OrderCreate.address` in `src/models.py`), not the raw text typed.

### Order Information (US-17) *(new, Slice 11)*

**TRK-49:** WHILE an order is shown (placed on the page, TRK-34, or looked up, TRK-51),
THE PAGE SHALL show in Section 3, **Order Information**: the name of the restaurant it was ordered from, the order number, the delivery address as recorded by the server, every ordered item with its quantity, unit price and line total, and the subtotal. The line totals and the subtotal are the server's (`line_total_cents`, `total_cents`); the page adds up nothing. No tax is modeled, so none is shown. Ex: 3 × Carne Asada Tacos at `$12.95`, 2 × Chicken Burrito at `$13.50`, 1 × Chips and Guacamole at `$6.99` -> subtotal `$72.84`. *(manual)*

**TRK-50:** THE PAGE SHALL show, below the subtotal, the total rounded to the nearest 5 cents: a remainder of 1 or 2 cents rounds down and a remainder of 3 or 4 cents rounds up (whole cents never fall exactly halfway). Ex: `$72.84` -> `$72.85`; `$20.97` -> `$20.95`; `$72.85` stays `$72.85`. The rounding is for display only: the order stored on the server keeps its exact total. *(manual)*

### Tracking (US-14)

**TRK-35:** WHEN tracking starts for an order,
THE PAGE SHALL call `GET /orders/{id}/tracking` right away and show the order id, the current status, the ETA, and the status history. *(manual)*

**TRK-36:** WHILE the order is not `CANCELLED`,
THE PAGE SHALL show the five steps `PLACED`, `PREPARING`, `READY`, `PICKED_UP`, `DELIVERED` in that order, with every step that appears in the history marked as reached and showing the time it was reached, and every other step shown unmarked, with no time and no text, so that it reads as not reached yet at a glance. *(manual)* *(amended 2026-10-31, Slice 11)*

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

**TRK-44:** *(amended 2026-10-31, Slice 11)* WHEN a new order is placed or looked up (TRK-51) while another order is being tracked,
THE PAGE SHALL stop tracking the old order, and SHALL ignore any tracking response for the old order that arrives afterward. *(manual)*

### Order lookup (US-18) *(new, Slice 11)*

**TRK-51:** WHEN the customer types an order number into the lookup box in the header and submits it (the button or Enter),
THE PAGE SHALL call `GET /orders/{id}`, and on `200` SHALL show that order in **Order Information** (TRK-49) and start tracking it (TRK-35). Ex: `3` -> Order #3. *(manual)*

**TRK-52:** IF the lookup box is empty or does not hold a whole number of 1 or more (Ex: `""`, `"abc"`, `"0"`, `"2.5"`) when it is submitted,
THEN THE PAGE SHALL show a short prompt next to the box saying so, SHALL NOT send any request, and SHALL change nothing else on the page. *(manual)*

**TRK-53:** IF a looked-up order does not exist (`404 ORDER_NOT_FOUND`, or `422` for a number too large to be an order id),
THEN THE PAGE SHALL show a short prompt next to the box that the order was not found, and SHALL change nothing else on the page: the order shown and tracked before stays. Any other failure shows the TRK-45 / TRK-46 message in the same place. *(manual)*

### Errors and safe display (US-15)

**TRK-45:** IF any API request returns an error body,
THEN THE PAGE SHALL show its code and message as returned. *(amended 2026-10-31, Slice 11)* Ex: an empty address -> `"VALIDATION_ERROR: The request body or parameters are invalid."` (the baseline wraps FastAPI's own request validation errors in the error body). *(manual)*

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
- ~~A "track an order by id" box. Declined; the demo flows from placing an order on the page.~~ **Reversed 2026-10-31 (Slice 11):** now TRK-51 to TRK-53.
- Delivery coordinates on the page (removed 2026-10-31, Slice 11; see TRK-32).
- Tax, tips, fees, or charging the rounded amount. The rounded total (TRK-50) is shown only.
- Automated tests of the page's JavaScript and browser automation (Ex: Playwright). Declined; the page's behavior is checked by hand.
- Authentication, payments, a mobile-specific layout, and any change to an existing endpoint, service, repository, schema, or seed data.

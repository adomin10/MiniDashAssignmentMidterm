"""The front-end page (Slice 10): served at GET /, the API unchanged, two source rules, and the
contract between the page's script and the API it calls.

pytest cannot run the page's JavaScript; its behavior is checked by hand (docs/verification.md,
Slice 10). These tests check what can be checked from Python.
"""

import re
from pathlib import Path

PAGE = (Path(__file__).resolve().parent.parent / "src" / "static" / "index.html").read_text(
    encoding="utf-8"
)

# design_frontend.md, Element IDs.
ELEMENT_IDS = [
    "restaurant-list",
    "menu-list",
    "address-input",
    "place-order-button",
    "form-message",
    "order-restaurant",
    "order-number",
    "order-address",
    "order-items",
    "order-subtotal",
    "order-total",
    "lookup-input",
    "lookup-button",
    "lookup-message",
    "tracking-order",
    "tracking-status",
    "tracking-eta",
    "tracking-history",
    "poll-state",
    "tracking-error",
]

ORDER = {"restaurant_id": 1, "items": [{"menu_item_id": 1, "quantity": 1}], "address": "1 A St"}


def test_trk25_root_serves_html_page(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    for element_id in ELEMENT_IDS:
        assert f'id="{element_id}"' in response.text, element_id


def test_trk26_api_schema_unchanged(client):
    # Written out by hand: the API's paths before the page was added. "/" must not be one.
    assert set(client.app.openapi()["paths"]) == {
        "/restaurants",
        "/restaurants/{restaurant_id}/menu",
        "/orders",
        "/orders/{order_id}",
        "/orders/{order_id}/status",
        "/orders/{order_id}/tracking",
    }


def test_trk32_page_never_sends_coordinates():
    for forbidden in ("delivery_lat", "delivery_lng", "lat-input", "lng-input"):
        assert forbidden not in PAGE, forbidden


def test_trk27_page_has_no_absolute_urls():
    for forbidden in ("http://", "https://", 'src="//', 'href="//', "url(//"):
        assert forbidden not in PAGE, forbidden


def test_trk47_page_never_writes_html():
    for forbidden in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
        assert forbidden not in PAGE, forbidden


def test_trk26_trk27_trk51_page_calls_only_existing_api_endpoints(client):
    """Every api("METHOD", path) call in the page's script is one of the five calls in
    design_frontend.md (so never PATCH), and each is a real route with that method."""
    calls = {
        (method, re.sub(r"\$\{[^}]+\}", "{id}", path))
        for method, path in re.findall(r'api\("([A-Z]+)", [`"]([^`"]+)[`"]', PAGE)
    }

    assert calls == {
        ("GET", "/restaurants"),
        ("GET", "/restaurants/{id}/menu"),
        ("POST", "/orders"),
        ("GET", "/orders/{id}"),
        ("GET", "/orders/{id}/tracking"),
    }
    routes = {
        re.sub(r"\{[^}]+\}", "{id}", path): methods
        for path, methods in client.app.openapi()["paths"].items()
    }
    for method, path in calls:
        assert method.lower() in routes[path], (method, path)


def test_trk28_trk29_trk34_trk35_trk49_api_returns_every_field_the_page_reads(client):
    """The fields the page reads (design_frontend.md) are in the real responses, and the
    page's script reads each one, so renaming one on either side fails here."""
    order = client.post("/orders", json=ORDER).json()
    looked_up = client.get(f"/orders/{order['id']}").json()
    tracking = client.get(f"/orders/{order['id']}/tracking").json()
    error = client.post("/orders", json={**ORDER, "delivery_lat": 1}).json()
    reads = {
        "restaurant": (
            client.get("/restaurants").json()[0],
            {"id", "name", "cuisine", "opens_at", "closes_at", "avg_prep_minutes"},
        ),
        "menu item": (client.get("/restaurants/1/menu").json()[0], {"id", "name", "price_cents"}),
        "placed order": (order, {"id", "restaurant_id", "address", "items", "total_cents"}),
        "looked-up order": (looked_up, {"id", "restaurant_id", "address", "items", "total_cents"}),
        "order item": (
            looked_up["items"][0],
            {"name", "quantity", "unit_price_cents", "line_total_cents"},
        ),
        "tracking": (
            tracking,
            {"order_id", "status", "estimated_arrival_at", "history", "poll_after_seconds"},
        ),
        "history entry": (tracking["history"][0], {"status", "changed_at"}),
        "error body": (error["error"], {"code", "message"}),
    }

    for name, (body, fields) in reads.items():
        assert fields <= body.keys(), (name, fields - body.keys())
        for field in fields:
            assert f".{field}" in PAGE, f"the page never reads {name}.{field}"

"""POST /orders, GET /orders/{id}, PATCH /orders/{id}/status."""

import pytest

# Restaurant 1: Kung Pao Chicken (id 1) is 1450, Pork Dumplings (id 3) is 899.
VALID_ORDER = {
    "restaurant_id": 1,
    "items": [{"menu_item_id": 1, "quantity": 2}, {"menu_item_id": 3, "quantity": 1}],
    "address": "16 W 61st St, New York, NY",
}

EXPECTED_ORDER = {
    "id": 1,
    "restaurant_id": 1,
    "status": "PLACED",
    "address": "16 W 61st St, New York, NY",
    "created_at": "2026-10-30T12:00:00Z",
    "estimated_arrival_at": "2026-10-30T12:29:00Z",  # 12:00 + 20 prep + 9 travel (3.0 km)
    "items": [
        {
            "menu_item_id": 1,
            "name": "Kung Pao Chicken",
            "quantity": 2,
            "unit_price_cents": 1450,
            "line_total_cents": 2900,
        },
        {
            "menu_item_id": 3,
            "name": "Pork Dumplings (6)",
            "quantity": 1,
            "unit_price_cents": 899,
            "line_total_cents": 899,
        },
    ],
    "total_cents": 3799,
}


def test_place_order_returns_the_new_order(client):
    response = client.post("/orders", json=VALID_ORDER)

    assert response.status_code == 201
    assert response.json() == EXPECTED_ORDER


def test_get_order_returns_the_stored_order(client):
    client.post("/orders", json=VALID_ORDER)

    response = client.get("/orders/1")

    assert response.status_code == 200
    assert response.json() == EXPECTED_ORDER


def test_get_unknown_order_is_404(client):
    response = client.get("/orders/999")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"


def test_order_for_unknown_restaurant_is_rejected_and_stores_nothing(client, count_rows):
    response = client.post("/orders", json={**VALID_ORDER, "restaurant_id": 999})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "UNKNOWN_RESTAURANT"
    assert count_rows("orders") == 0
    assert count_rows("order_items") == 0


def test_item_from_another_restaurant_is_rejected_and_stores_nothing(client, count_rows):
    # Menu item 4 (Margherita Pizza) belongs to restaurant 2, not 1.
    order = {
        **VALID_ORDER,
        "items": [{"menu_item_id": 1, "quantity": 1}, {"menu_item_id": 4, "quantity": 1}],
    }

    response = client.post("/orders", json=order)

    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "INVALID_MENU_ITEM"
    assert "[4]" in error["message"]
    assert count_rows("orders") == 0
    assert count_rows("order_items") == 0


@pytest.mark.parametrize(
    "change",
    [
        {"items": []},
        {"items": [{"menu_item_id": 1, "quantity": 0}]},
        {"items": [{"menu_item_id": 1, "quantity": 101}]},
        {"address": "   "},
        {"restaurant_id": 2**63},
    ],
    ids=["no-items", "quantity-0", "quantity-101", "blank-address", "id-too-large"],
)
def test_invalid_order_body_is_422_and_stores_nothing(client, count_rows, change):
    response = client.post("/orders", json={**VALID_ORDER, **change})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert count_rows("orders") == 0


def test_quantity_limits_are_inclusive(client):
    # 1 and 100 are the smallest and largest allowed quantities.
    order = {
        **VALID_ORDER,
        "items": [{"menu_item_id": 1, "quantity": 1}, {"menu_item_id": 2, "quantity": 100}],
    }

    response = client.post("/orders", json=order)

    assert response.status_code == 201
    assert response.json()["total_cents"] == 1450 + 100 * 1100


def test_update_status_changes_and_persists_it(client):
    client.post("/orders", json=VALID_ORDER)

    response = client.patch("/orders/1/status", json={"status": "PREPARING"})

    assert response.status_code == 200
    assert response.json()["status"] == "PREPARING"
    assert client.get("/orders/1").json()["status"] == "PREPARING"


def test_update_to_unknown_status_is_422_and_changes_nothing(client):
    client.post("/orders", json=VALID_ORDER)

    response = client.patch("/orders/1/status", json={"status": "TELEPORTED"})

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"
    assert client.get("/orders/1").json()["status"] == "PLACED"


def test_update_status_of_unknown_order_is_404(client):
    response = client.patch("/orders/999/status", json={"status": "READY"})

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "ORDER_NOT_FOUND"

"""GET /restaurants and GET /restaurants/{id}/menu. Expected values are the seed data, written out."""


def test_list_restaurants_returns_all_five_seeded(client):
    response = client.get("/restaurants")

    assert response.status_code == 200
    body = response.json()
    assert [r["id"] for r in body] == [1, 2, 3, 4, 5]
    assert body[0] == {
        "id": 1,
        "name": "Lotus Garden",
        "cuisine": "Chinese",
        "opens_at": "11:00",
        "closes_at": "22:00",
        "avg_prep_minutes": 20,
    }


def test_menu_lists_only_that_restaurants_items(client):
    response = client.get("/restaurants/2/menu")

    assert response.status_code == 200
    assert response.json() == [
        {"id": 4, "name": "Margherita Pizza", "price_cents": 1600},
        {"id": 5, "name": "Spaghetti Carbonara", "price_cents": 1750},
        {"id": 6, "name": "Tiramisu", "price_cents": 850},
    ]


def test_menu_for_unknown_restaurant_is_404(client):
    response = client.get("/restaurants/999/menu")

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESTAURANT_NOT_FOUND"


def test_menu_with_out_of_range_id_is_422_not_500(client):
    response = client.get(f"/restaurants/{2**63}/menu")

    assert response.status_code == 422
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"

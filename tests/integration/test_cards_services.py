import pytest

CARD = {
    "name": "Snorlax",
    "expansion": "Jungle",
    "rarity": "Rare",
    "card_number": "11/64",
}


def _create(client, admin_headers, **overrides):
    return client.post(
        "/api/v1/cards/", json={**CARD, **overrides}, headers=admin_headers
    )


def test_get_missing_card_returns_uniform_404(client):
    res = client.get("/api/v1/cards/99999")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "CARD_NOT_FOUND"


def test_update_with_empty_body_returns_400(client, admin_headers):
    card_id = _create(client, admin_headers).json()["id"]
    res = client.put(f"/api/v1/cards/{card_id}", json={}, headers=admin_headers)
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "EMPTY_UPDATE"


def test_update_ignores_null_fields(client, admin_headers):
    card_id = _create(client, admin_headers).json()["id"]
    res = client.put(
        f"/api/v1/cards/{card_id}",
        json={"name": None, "rarity": "Common"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    assert res.json()["name"] == "Snorlax"
    assert res.json()["rarity"] == "Common"


def test_delete_card_in_inventory_returns_409(client, admin_headers, user_headers):
    card_id = _create(client, admin_headers).json()["id"]
    added = client.post(
        "/api/v1/inventory/",
        json={"card_id": card_id, "condition": "MINT", "is_for_trade": True},
        headers=user_headers,
    )
    assert added.status_code == 201
    res = client.delete(f"/api/v1/cards/{card_id}", headers=admin_headers)
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "CARD_IN_USE"


@pytest.mark.parametrize(
    "field,value",
    [
        ("name", ""),
        ("name", "   "),
        ("name", "x" * 101),
        ("expansion", ""),
        ("rarity", "x" * 51),
        ("card_number", ""),
        ("card_number", "x" * 21),
    ],
)
def test_create_card_rejects_empty_or_too_long_fields(
    client, admin_headers, field, value
):
    res = _create(client, admin_headers, **{field: value})
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_update_card_rejects_empty_or_too_long_fields(client, admin_headers):
    card_id = _create(client, admin_headers).json()["id"]
    for payload in ({"name": ""}, {"rarity": "x" * 51}, {"card_number": "   "}):
        res = client.put(
            f"/api/v1/cards/{card_id}", json=payload, headers=admin_headers
        )
        assert res.status_code == 422


def test_create_card_trims_whitespace(client, admin_headers):
    res = _create(client, admin_headers, name="  Mew  ")
    assert res.status_code == 201
    assert res.json()["name"] == "Mew"

CARD = {
    "name": "Snorlax",
    "expansion": "Jungle",
    "rarity": "Rare",
    "card_number": "11/64",
}


def _card(client, admin_headers):
    return client.post("/api/v1/cards/", json=CARD, headers=admin_headers).json()["id"]


def _inventory_item(client, admin_headers, user_headers):
    card_id = _card(client, admin_headers)
    res = client.post(
        "/api/v1/inventory/",
        json={"card_id": card_id, "condition": "MINT", "is_for_trade": True},
        headers=user_headers,
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_card_update_with_only_null_fields_returns_400(client, admin_headers):
    card_id = _card(client, admin_headers)
    res = client.put(
        f"/api/v1/cards/{card_id}",
        json={"name": None, "rarity": None},
        headers=admin_headers,
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "EMPTY_UPDATE"


def test_card_update_with_null_keeps_the_stored_value(client, admin_headers):
    card_id = _card(client, admin_headers)
    res = client.put(
        f"/api/v1/cards/{card_id}",
        json={"expansion": None, "card_number": "99/64"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    assert res.json()["expansion"] == "Jungle"
    assert res.json()["card_number"] == "99/64"


def test_inventory_patch_with_only_null_fields_returns_400(
    client, admin_headers, user_headers
):
    item_id = _inventory_item(client, admin_headers, user_headers)
    res = client.patch(
        f"/api/v1/inventory/{item_id}",
        json={"condition": None, "is_for_trade": None},
        headers=user_headers,
    )
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "EMPTY_UPDATE"


def test_inventory_patch_with_null_keeps_the_stored_value(
    client, admin_headers, user_headers
):
    item_id = _inventory_item(client, admin_headers, user_headers)
    res = client.patch(
        f"/api/v1/inventory/{item_id}",
        json={"condition": None, "is_for_trade": False},
        headers=user_headers,
    )
    assert res.status_code == 200
    assert res.json()["condition"] == "MINT"
    assert res.json()["is_for_trade"] is False

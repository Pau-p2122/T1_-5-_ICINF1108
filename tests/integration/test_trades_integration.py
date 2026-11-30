from app.infrastructure.models.orm_models import CardModel, UserCardInventoryModel
from app.security.tokens import create_access_token


def _headers_for(user) -> dict:
    return {"Authorization": f"Bearer {create_access_token(user.id, user.role)}"}


def _create_inventory_card(
    db_session, user_id: int, name: str, is_for_trade: bool = True
):
    card = CardModel(
        name=name,
        expansion="Base Set",
        rarity="Rare",
        card_number="1/100",
    )
    db_session.add(card)
    db_session.commit()
    db_session.refresh(card)

    inv_item = UserCardInventoryModel(
        user_id=user_id,
        card_id=card.id,
        is_for_trade=is_for_trade,
    )
    db_session.add(inv_item)
    db_session.commit()
    db_session.refresh(inv_item)
    return inv_item


def test_create_list_get_and_accept_trade_transfers_ownership(
    client, db_session, sample_user, second_user, user_headers
):
    sender_item = _create_inventory_card(db_session, sample_user.id, "Bulbasaur", True)
    receiver_item = _create_inventory_card(
        db_session, second_user.id, "Charmander", True
    )
    receiver_headers = _headers_for(second_user)

    create_res = client.post(
        "/api/v1/trades/",
        json={
            "receiver_id": second_user.id,
            "items": [
                {"inventory_item_id": sender_item.id, "is_offered_by_sender": True},
                {"inventory_item_id": receiver_item.id, "is_offered_by_sender": False},
            ],
        },
        headers=user_headers,
    )
    assert create_res.status_code == 201
    offer = create_res.json()
    assert offer["status"] == "PENDING"
    assert offer["sender_id"] == sample_user.id
    assert offer["receiver_id"] == second_user.id

    list_res = client.get("/api/v1/trades/?trade_status=PENDING", headers=user_headers)
    assert list_res.status_code == 200
    assert any(t["id"] == offer["id"] for t in list_res.json())

    detail_res = client.get(f"/api/v1/trades/{offer['id']}", headers=user_headers)
    assert detail_res.status_code == 200
    assert detail_res.json()["id"] == offer["id"]

    accept_res = client.post(
        f"/api/v1/trades/{offer['id']}/accept",
        headers=receiver_headers,
    )
    assert accept_res.status_code == 200

    db_session.refresh(sender_item)
    db_session.refresh(receiver_item)
    assert sender_item.user_id == second_user.id
    assert receiver_item.user_id == sample_user.id

    # No se puede aceptar dos veces un intercambio ya ACCEPTED
    second_accept = client.post(
        f"/api/v1/trades/{offer['id']}/accept",
        headers=receiver_headers,
    )
    assert second_accept.status_code == 400


def test_cannot_trade_with_self_or_unavailable_item(
    client, db_session, sample_user, second_user, user_headers
):
    own_item = _create_inventory_card(db_session, sample_user.id, "Squirtle", True)
    locked_item = _create_inventory_card(db_session, second_user.id, "Mewtwo", False)

    self_trade = client.post(
        "/api/v1/trades/",
        json={
            "receiver_id": sample_user.id,
            "items": [{"inventory_item_id": own_item.id, "is_offered_by_sender": True}],
        },
        headers=user_headers,
    )
    assert self_trade.status_code == 400

    unavailable_trade = client.post(
        "/api/v1/trades/",
        json={
            "receiver_id": second_user.id,
            "items": [
                {"inventory_item_id": own_item.id, "is_offered_by_sender": True},
                {"inventory_item_id": locked_item.id, "is_offered_by_sender": False},
            ],
        },
        headers=user_headers,
    )
    assert unavailable_trade.status_code == 400


def test_reject_and_cancel_trade_permissions_and_states(
    client, db_session, sample_user, second_user, user_headers
):
    sender_item_1 = _create_inventory_card(db_session, sample_user.id, "Onix", True)
    receiver_item_1 = _create_inventory_card(
        db_session, second_user.id, "Geodude", True
    )
    receiver_headers = _headers_for(second_user)

    offer_1 = client.post(
        "/api/v1/trades/",
        json={
            "receiver_id": second_user.id,
            "items": [
                {"inventory_item_id": sender_item_1.id, "is_offered_by_sender": True},
                {
                    "inventory_item_id": receiver_item_1.id,
                    "is_offered_by_sender": False,
                },
            ],
        },
        headers=user_headers,
    ).json()

    # Emisor no puede rechazar una oferta dirigida al receptor
    forbidden_reject = client.post(
        f"/api/v1/trades/{offer_1['id']}/reject",
        headers=user_headers,
    )
    assert forbidden_reject.status_code == 403

    reject_res = client.post(
        f"/api/v1/trades/{offer_1['id']}/reject",
        headers=receiver_headers,
    )
    assert reject_res.status_code == 200

    # Segunda oferta para probar cancelación por el emisor
    sender_item_2 = _create_inventory_card(db_session, sample_user.id, "Psyduck", True)
    receiver_item_2 = _create_inventory_card(
        db_session, second_user.id, "Slowpoke", True
    )

    offer_2 = client.post(
        "/api/v1/trades/",
        json={
            "receiver_id": second_user.id,
            "items": [
                {"inventory_item_id": sender_item_2.id, "is_offered_by_sender": True},
                {
                    "inventory_item_id": receiver_item_2.id,
                    "is_offered_by_sender": False,
                },
            ],
        },
        headers=user_headers,
    ).json()

    # Receptor no puede cancelar oferta de otro emisor
    forbidden_cancel = client.post(
        f"/api/v1/trades/{offer_2['id']}/cancel",
        headers=receiver_headers,
    )
    assert forbidden_cancel.status_code == 403

    cancel_res = client.post(
        f"/api/v1/trades/{offer_2['id']}/cancel",
        headers=user_headers,
    )
    assert cancel_res.status_code == 200

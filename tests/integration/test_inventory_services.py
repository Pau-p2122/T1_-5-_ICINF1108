from datetime import datetime, timezone

import pytest

from app.infrastructure.models.orm_models import (
    CardModel,
    TradeOfferItemModel,
    TradeOfferModel,
    UserCardInventoryModel,
)


def _make_item(db_session, user_id, name="Eevee"):
    card = CardModel(name=name, expansion="Jungle", rarity="Rare", card_number="1/64")
    db_session.add(card)
    db_session.commit()
    db_session.refresh(card)
    item = UserCardInventoryModel(user_id=user_id, card_id=card.id, is_for_trade=True)
    db_session.add(item)
    db_session.commit()
    db_session.refresh(item)
    return card, item


def test_add_card_with_invalid_condition_returns_422(
    client, db_session, sample_user, user_headers
):
    card, _ = _make_item(db_session, sample_user.id)
    res = client.post(
        "/api/v1/inventory/",
        json={"card_id": card.id, "condition": "BROKEN"},
        headers=user_headers,
    )
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.parametrize("card_id", [0, -5])
def test_add_card_with_non_positive_id_returns_422(client, user_headers, card_id):
    res = client.post(
        "/api/v1/inventory/", json={"card_id": card_id}, headers=user_headers
    )
    assert res.status_code == 422


def test_add_missing_card_returns_404(client, user_headers):
    res = client.post(
        "/api/v1/inventory/", json={"card_id": 99999}, headers=user_headers
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "CARD_NOT_FOUND"


def test_add_card_defaults_to_mint(client, db_session, sample_user, user_headers):
    card, _ = _make_item(db_session, sample_user.id)
    res = client.post(
        "/api/v1/inventory/", json={"card_id": card.id}, headers=user_headers
    )
    assert res.status_code == 201
    assert res.json()["condition"] == "MINT"


def test_admin_reading_missing_user_inventory_returns_404(client, admin_headers):
    res = client.get("/api/v1/inventory/99999", headers=admin_headers)
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "USER_NOT_FOUND"


def test_patch_own_item(client, db_session, sample_user, user_headers):
    _, item = _make_item(db_session, sample_user.id)
    res = client.patch(
        f"/api/v1/inventory/{item.id}",
        json={"condition": "PLAYED", "is_for_trade": False},
        headers=user_headers,
    )
    assert res.status_code == 200
    assert res.json()["condition"] == "PLAYED"
    assert res.json()["is_for_trade"] is False


def test_patch_with_empty_body_returns_400(
    client, db_session, sample_user, user_headers
):
    _, item = _make_item(db_session, sample_user.id)
    res = client.patch(f"/api/v1/inventory/{item.id}", json={}, headers=user_headers)
    assert res.status_code == 400
    assert res.json()["error"]["code"] == "EMPTY_UPDATE"


def test_patch_with_invalid_condition_returns_422(
    client, db_session, sample_user, user_headers
):
    _, item = _make_item(db_session, sample_user.id)
    res = client.patch(
        f"/api/v1/inventory/{item.id}",
        json={"condition": "BROKEN"},
        headers=user_headers,
    )
    assert res.status_code == 422


def test_patch_missing_item_returns_404(client, user_headers):
    res = client.patch(
        "/api/v1/inventory/99999", json={"is_for_trade": False}, headers=user_headers
    )
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "INVENTORY_ITEM_NOT_FOUND"


def test_patch_other_users_item_returns_403(
    client, db_session, second_user, user_headers
):
    _, item = _make_item(db_session, second_user.id)
    res = client.patch(
        f"/api/v1/inventory/{item.id}",
        json={"is_for_trade": False},
        headers=user_headers,
    )
    assert res.status_code == 403
    assert res.json()["error"]["code"] == "FORBIDDEN"


def test_admin_can_patch_any_item(client, db_session, second_user, admin_headers):
    _, item = _make_item(db_session, second_user.id)
    res = client.patch(
        f"/api/v1/inventory/{item.id}",
        json={"condition": "DAMAGED"},
        headers=admin_headers,
    )
    assert res.status_code == 200


def test_delete_own_item(client, db_session, sample_user, user_headers):
    _, item = _make_item(db_session, sample_user.id)
    assert (
        client.delete(f"/api/v1/inventory/{item.id}", headers=user_headers).status_code
        == 204
    )
    inv = client.get("/api/v1/inventory/me", headers=user_headers).json()
    assert inv["total_items"] == 0


def test_delete_other_users_item_returns_403(
    client, db_session, second_user, user_headers
):
    _, item = _make_item(db_session, second_user.id)
    assert (
        client.delete(f"/api/v1/inventory/{item.id}", headers=user_headers).status_code
        == 403
    )


def test_delete_missing_item_returns_404(client, user_headers):
    assert (
        client.delete("/api/v1/inventory/99999", headers=user_headers).status_code
        == 404
    )


def test_delete_item_in_pending_trade_returns_409(
    client, db_session, sample_user, second_user, user_headers
):
    _, mine = _make_item(db_session, sample_user.id, "Abra")
    _, theirs = _make_item(db_session, second_user.id, "Kadabra")
    trade = TradeOfferModel(
        sender_id=sample_user.id,
        receiver_id=second_user.id,
        status="PENDING",
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    db_session.add(trade)
    db_session.flush()
    db_session.add_all(
        [
            TradeOfferItemModel(
                trade_offer_id=trade.id,
                inventory_item_id=mine.id,
                is_offered_by_sender=True,
            ),
            TradeOfferItemModel(
                trade_offer_id=trade.id,
                inventory_item_id=theirs.id,
                is_offered_by_sender=False,
            ),
        ]
    )
    db_session.commit()

    res = client.delete(f"/api/v1/inventory/{mine.id}", headers=user_headers)
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "ITEM_IN_PENDING_TRADE"

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.application.services.trade_service import accept_trade_service
from app.infrastructure.models.orm_models import (
    CardCondition,
    CardModel,
    TradeOfferItemModel,
    TradeOfferModel,
    UserCardInventoryModel,
    UserModel,
)
from app.security.passwords import hash_password

PG_URL = os.getenv("TEST_DATABASE_URL", "")


@pytest.mark.skipif(
    not PG_URL.startswith("postgresql"),
    reason="Define TEST_DATABASE_URL con una URL postgresql:// para probar concurrencia real con FOR UPDATE.",
)
def test_concurrent_accept_trade_on_postgresql():
    engine = create_engine(PG_URL)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with SessionLocal() as setup_db:
        sender = UserModel(
            email="pg_sender@tcg.cl",
            password_hash=hash_password("SenderPass123!"),
            role="collector",
            token_version=1,
        )
        receiver = UserModel(
            email="pg_receiver@tcg.cl",
            password_hash=hash_password("ReceiverPass123!"),
            role="collector",
            token_version=1,
        )
        card_a = CardModel(
            name="PG Card A", expansion="Set 1", rarity="Rare", card_number="1/10"
        )
        card_b = CardModel(
            name="PG Card B", expansion="Set 1", rarity="Rare", card_number="2/10"
        )
        setup_db.add_all([sender, receiver, card_a, card_b])
        setup_db.flush()

        item_a = UserCardInventoryModel(
            user_id=sender.id,
            card_id=card_a.id,
            condition=CardCondition.MINT,
            is_for_trade=True,
        )
        item_b = UserCardInventoryModel(
            user_id=receiver.id,
            card_id=card_b.id,
            condition=CardCondition.MINT,
            is_for_trade=True,
        )
        setup_db.add_all([item_a, item_b])
        setup_db.flush()

        trade = TradeOfferModel(
            sender_id=sender.id,
            receiver_id=receiver.id,
            status="PENDING",
            created_at="2026-11-29T00:00:00+00:00",
        )
        setup_db.add(trade)
        setup_db.flush()

        setup_db.add_all(
            [
                TradeOfferItemModel(
                    trade_offer_id=trade.id,
                    inventory_item_id=item_a.id,
                    is_offered_by_sender=True,
                ),
                TradeOfferItemModel(
                    trade_offer_id=trade.id,
                    inventory_item_id=item_b.id,
                    is_offered_by_sender=False,
                ),
            ]
        )
        setup_db.commit()
        trade_id = trade.id
        receiver_id = receiver.id
        item_a_id = item_a.id
        item_b_id = item_b.id

    def _attempt():
        with SessionLocal() as worker_db:
            try:
                accept_trade_service(
                    worker_db, trade_id=trade_id, current_user_id=receiver_id
                )
                return "ok"
            except Exception as exc:
                return f"err:{getattr(exc, 'status_code', type(exc).__name__)}"

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: _attempt(), range(2)))

        assert results.count("ok") == 1
        assert len([r for r in results if r.startswith("err:")]) == 1

        with SessionLocal() as verify_db:
            final_trade = (
                verify_db.query(TradeOfferModel).filter_by(id=trade_id).first()
            )
            final_a = (
                verify_db.query(UserCardInventoryModel).filter_by(id=item_a_id).first()
            )
            final_b = (
                verify_db.query(UserCardInventoryModel).filter_by(id=item_b_id).first()
            )
            assert final_trade.status == "ACCEPTED"
            assert final_a.user_id == receiver_id
            assert final_b.user_id != receiver_id
    finally:
        with SessionLocal() as cleanup_db:
            cleanup_db.query(TradeOfferItemModel).filter(
                TradeOfferItemModel.trade_offer_id == trade_id
            ).delete()
            cleanup_db.query(TradeOfferModel).filter(
                TradeOfferModel.id == trade_id
            ).delete()
            cleanup_db.query(UserCardInventoryModel).filter(
                UserCardInventoryModel.id.in_([item_a_id, item_b_id])
            ).delete()
            cleanup_db.query(CardModel).filter(
                CardModel.name.in_(["PG Card A", "PG Card B"])
            ).delete()
            cleanup_db.query(UserModel).filter(
                UserModel.email.in_(["pg_sender@tcg.cl", "pg_receiver@tcg.cl"])
            ).delete()
            cleanup_db.commit()
        engine.dispose()

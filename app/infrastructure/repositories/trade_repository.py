from sqlalchemy.orm import Session

from app.infrastructure.models.orm_models import (
    TradeOfferItemModel,
    TradeOfferModel,
    UserCardInventoryModel,
    UserModel,
)


class TradeRepository:
    def __init__(self, db: Session):
        self.db = db

    def _supports_row_lock(self) -> bool:
        bind = self.db.get_bind()
        return bind is not None and bind.dialect.name != "sqlite"

    def get_user_by_id(self, user_id: int) -> UserModel | None:
        return self.db.query(UserModel).filter(UserModel.id == user_id).first()

    def get_inventory_item_by_id(
        self, item_id: int, for_update: bool = False
    ) -> UserCardInventoryModel | None:
        query = self.db.query(UserCardInventoryModel).filter(
            UserCardInventoryModel.id == item_id
        )
        if for_update and self._supports_row_lock():
            query = query.with_for_update()
        return query.first()

    def create_offer(
        self,
        sender_id: int,
        receiver_id: int,
        created_at: str,
        items_data: list[dict],
    ) -> TradeOfferModel:
        offer = TradeOfferModel(
            sender_id=sender_id,
            receiver_id=receiver_id,
            status="PENDING",
            created_at=created_at,
        )
        self.db.add(offer)
        self.db.flush()

        for item in items_data:
            offer_item = TradeOfferItemModel(
                trade_offer_id=offer.id,
                inventory_item_id=item["inventory_item_id"],
                is_offered_by_sender=item["is_offered_by_sender"],
            )
            self.db.add(offer_item)

        self.db.flush()
        self.db.refresh(offer)
        return offer

    def get_by_id(
        self, trade_id: int, for_update: bool = False
    ) -> TradeOfferModel | None:
        query = self.db.query(TradeOfferModel).filter(TradeOfferModel.id == trade_id)
        if for_update and self._supports_row_lock():
            query = query.with_for_update()
        return query.first()

    def list_for_user(
        self,
        user_id: int,
        status_filter: str | None = None,
    ) -> list[TradeOfferModel]:
        query = self.db.query(TradeOfferModel).filter(
            (TradeOfferModel.sender_id == user_id)
            | (TradeOfferModel.receiver_id == user_id)
        )
        if status_filter:
            query = query.filter(TradeOfferModel.status == status_filter)
        return query.order_by(TradeOfferModel.id.desc()).all()

    def save_changes(self) -> None:
        self.db.flush()

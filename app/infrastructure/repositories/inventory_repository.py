from sqlalchemy.orm import Session

from app.infrastructure.models.orm_models import (
    CardModel,
    TradeOfferItemModel,
    TradeOfferModel,
    UserCardInventoryModel,
    UserModel,
)
from app.infrastructure.models.orm_models import CardModel, UserCardInventoryModel
from app.presentation.schemas.inventory_schemas import UserInventoryAdd


class InventoryRepository:
    def __init__(self, db: Session):
        self.db = db

    def check_user_exists(self, user_id: int) -> bool:
        return (
            self.db.query(UserModel.id).filter(UserModel.id == user_id).first()
            is not None
        )

    def check_card_exists(self, card_id: int):
        return self.db.query(CardModel).filter(CardModel.id == card_id).first()

    def add_to_inventory(self, user_id: int, data: UserInventoryAdd):
        inventory_item = UserCardInventoryModel(
            user_id=user_id,
            card_id=data.card_id,
            condition=data.condition,
            is_for_trade=data.is_for_trade,
        )
        self.db.add(inventory_item)
        self.db.commit()
        self.db.refresh(inventory_item)
        return inventory_item

    def get_by_user_id(self, user_id: int):
        return (
            self.db.query(UserCardInventoryModel)
            .filter(UserCardInventoryModel.user_id == user_id)
            .all()
        )

    def get_item(self, item_id: int):
        return (
            self.db.query(UserCardInventoryModel)
            .filter(UserCardInventoryModel.id == item_id)
            .first()
        )

    def update_item(self, item, changes: dict):
        for field, value in changes.items():
            setattr(item, field, value)
        self.db.commit()
        self.db.refresh(item)
        return item

    def is_in_pending_trade(self, item_id: int) -> bool:
        """True si la carta está incluida en un intercambio todavía pendiente."""
        return (
            self.db.query(TradeOfferItemModel.id)
            .join(
                TradeOfferModel,
                TradeOfferModel.id == TradeOfferItemModel.trade_offer_id,
            )
            .filter(
                TradeOfferItemModel.inventory_item_id == item_id,
                TradeOfferModel.status == "PENDING",
            )
            .first()
            is not None
        )

    def delete_item(self, item) -> None:
        self.db.delete(item)
        self.db.commit()
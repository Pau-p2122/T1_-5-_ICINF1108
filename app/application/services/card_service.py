

from app.infrastructure.repositories.card_repository import CardRepository


class CardService:
    def __init__(self, repository: CardRepository):
        self.repository = repository

    def create_card(self, data):
        return self.repository.create(
            name=data.name,
            expansion=data.expansion,
            rarity=data.rarity,
            card_number=data.card_number,
        )

    def get_filtered_cards(
        self, skip, limit, search, expansion, rarity, sort_by, sort_order
    ):
        total, items = self.repository.get_all(
            skip, limit, search, expansion, rarity, sort_by, sort_order
        )
        return {"total": total, "limit": limit, "offset": skip, "items": items}
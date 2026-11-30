from app.domain.exceptions.business_exceptions import BusinessException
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

    def get_card_by_id(self, card_id: int):
        card = self.repository.get_by_id(card_id)
        if card is None:
            raise BusinessException("Carta no encontrada.", 404, "CARD_NOT_FOUND")
        return card

    def update_card(self, card_id: int, data):
        card = self.get_card_by_id(card_id)
        # Se ignoran los campos que no vienen o que vienen como null
        changes = {
            field: value
            for field, value in data.model_dump(exclude_unset=True).items()
            if value is not None
        }
        if not changes:
            raise BusinessException(
                "Debes enviar al menos un campo para actualizar.",
                400,
                "EMPTY_UPDATE",
            )
        return self.repository.update(card, changes)

    def delete_card(self, card_id: int) -> None:
        card = self.get_card_by_id(card_id)
        if self.repository.is_in_use(card_id):
            raise BusinessException(
                "No se puede eliminar una carta que está en el inventario de algún usuario.",
                409,
                "CARD_IN_USE",
            )
        self.repository.delete(card)

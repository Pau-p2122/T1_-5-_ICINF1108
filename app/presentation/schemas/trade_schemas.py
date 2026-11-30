from typing import List

from pydantic import BaseModel, ConfigDict, Field


class TradeOfferItemCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "inventory_item_id": 1,
                "is_offered_by_sender": True,
            }
        }
    )

    inventory_item_id: int = Field(..., description="ID del ítem en el inventario")
    is_offered_by_sender: bool = Field(
        ..., description="True si la carta es del emisor, False si es del receptor"
    )


class TradeOfferCreate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "receiver_id": 2,
                "items": [
                    {"inventory_item_id": 1, "is_offered_by_sender": True},
                    {"inventory_item_id": 5, "is_offered_by_sender": False},
                ],
            }
        }
    )

    receiver_id: int = Field(
        ..., description="ID del usuario que recibe la propuesta de intercambio"
    )
    items: List[TradeOfferItemCreate] = Field(
        ...,
        description="Lista de cartas involucradas en el trueque (ofrecidas y solicitadas)",
    )


class TradeOfferItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    trade_offer_id: int
    inventory_item_id: int
    is_offered_by_sender: bool


class TradeOfferResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 10,
                "sender_id": 1,
                "receiver_id": 2,
                "status": "pending",
                "created_at": "2026-11-29T12:00:00Z",
                "items": [
                    {
                        "id": 100,
                        "trade_offer_id": 10,
                        "inventory_item_id": 1,
                        "is_offered_by_sender": True,
                    }
                ],
            }
        },
    )

    id: int
    sender_id: int
    receiver_id: int
    status: str
    created_at: str
    items: List[TradeOfferItemResponse] = []

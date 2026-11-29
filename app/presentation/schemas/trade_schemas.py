from typing import List

from pydantic import BaseModel, ConfigDict, Field


class TradeOfferItemCreate(BaseModel):
    inventory_item_id: int = Field(
        ...,
        gt=0,
        description="ID del ítem en el inventario",
        examples=[1],
    )
    is_offered_by_sender: bool = Field(
        ...,
        description="True si la carta es del emisor, False si es del receptor",
        examples=[True],
    )


class TradeOfferCreate(BaseModel):
    receiver_id: int = Field(
        ...,
        gt=0,
        description="ID del usuario que recibe la propuesta de intercambio",
        examples=[2],
    )
    items: List[TradeOfferItemCreate] = Field(
        ...,
        min_length=1,
        description="Lista de cartas involucradas en el trueque (ofrecidas y solicitadas)",
    )

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "receiver_id": 2,
                    "items": [
                        {
                            "inventory_item_id": 1,
                            "is_offered_by_sender": True,
                        },
                        {
                            "inventory_item_id": 4,
                            "is_offered_by_sender": False,
                        },
                    ],
                }
            ]
        }
    )


class TradeOfferItemResponse(BaseModel):
    id: int
    trade_offer_id: int
    inventory_item_id: int
    is_offered_by_sender: bool

    model_config = ConfigDict(from_attributes=True)


class TradeOfferResponse(BaseModel):
    id: int
    sender_id: int
    receiver_id: int
    status: str
    created_at: str
    items: List[TradeOfferItemResponse] = []

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "examples": [
                {
                    "id": 10,
                    "sender_id": 1,
                    "receiver_id": 2,
                    "status": "PENDING",
                    "created_at": "2026-11-29T05:00:00+00:00",
                    "items": [
                        {
                            "id": 21,
                            "trade_offer_id": 10,
                            "inventory_item_id": 1,
                            "is_offered_by_sender": True,
                        }
                    ],
                }
            ]
        },
    )


class TradeActionResponse(BaseModel):
    message: str
    trade_id: int

    model_config = ConfigDict(
        json_schema_extra={
            "examples": [
                {
                    "message": "¡Intercambio aceptado con éxito y cartas transferidas!",
                    "trade_id": 10,
                }
            ]
        }
    )

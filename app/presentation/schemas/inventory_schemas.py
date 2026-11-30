from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.infrastructure.models.orm_models import CardCondition
from app.presentation.schemas.card_schemas import CardResponse


class UserInventoryAdd(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "card_id": 1,
                "condition": "NEAR_MINT",
                "is_for_trade": True,
            }
        }
    )

    card_id: int = Field(
        ...,
        gt=0,
        description="ID de la carta del catálogo general",
        examples=[1],
    )
    condition: CardCondition = Field(
        CardCondition.MINT,
        description="Condición física de la carta: MINT, NEAR_MINT, PLAYED o DAMAGED",
        examples=["NEAR_MINT"],
    )
    is_for_trade: bool = Field(
        True,
        description="Indica si el usuario la puso en el mercado para trueque",
        examples=[True],
    )


class UserInventoryUpdate(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "condition": "PLAYED",
                "is_for_trade": False,
            }
        }
    )

    condition: Optional[CardCondition] = Field(
        None,
        description="Nueva condición: MINT, NEAR_MINT, PLAYED o DAMAGED",
        examples=["PLAYED"],
    )
    is_for_trade: Optional[bool] = Field(
        None,
        description="Poner o sacar la carta del mercado de trueque",
        examples=[False],
    )


class UserInventoryItemResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 10,
                "user_id": 2,
                "card_id": 1,
                "condition": "NEAR_MINT",
                "is_for_trade": True,
                "card": {
                    "id": 1,
                    "name": "Charizard",
                    "expansion": "Base Set",
                    "rarity": "Holo Rare",
                    "card_number": "4/102",
                },
            }
        },
    )

    id: int
    user_id: int
    card_id: int
    condition: CardCondition
    is_for_trade: bool
    card: CardResponse  # Incluye los detalles de la carta gracias a la relación ORM


class UserInventoryResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "user_id": 2,
                "total_items": 1,
                "items": [
                    {
                        "id": 10,
                        "user_id": 2,
                        "card_id": 1,
                        "condition": "NEAR_MINT",
                        "is_for_trade": True,
                        "card": {
                            "id": 1,
                            "name": "Charizard",
                            "expansion": "Base Set",
                            "rarity": "Holo Rare",
                            "card_number": "4/102",
                        },
                    }
                ],
            }
        },
    )

    user_id: int
    total_items: int
    items: List[UserInventoryItemResponse]

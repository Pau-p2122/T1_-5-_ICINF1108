from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.infrastructure.models.orm_models import CardCondition
from app.presentation.schemas.card_schemas import CardResponse


class UserInventoryAdd(BaseModel):
    card_id: int = Field(..., gt=0, description="ID de la carta del catálogo general")
    condition: CardCondition = Field(
        CardCondition.MINT,
        description="Condición física de la carta: MINT, NEAR_MINT, PLAYED o DAMAGED",
    )
    is_for_trade: bool = Field(
        True, description="Indica si el usuario la puso en el mercado para trueque"
    )


class UserInventoryUpdate(BaseModel):
    condition: Optional[CardCondition] = Field(
        None, description="Nueva condición: MINT, NEAR_MINT, PLAYED o DAMAGED"
    )
    is_for_trade: Optional[bool] = Field(
        None, description="Poner o sacar la carta del mercado de trueque"
    )


class UserInventoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    card_id: int
    condition: CardCondition
    is_for_trade: bool
    card: CardResponse  # Incluye los detalles de la carta gracias a la relación ORM


class UserInventoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    total_items: int
    items: List[UserInventoryItemResponse]
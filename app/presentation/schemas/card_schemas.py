from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

NAME_MAX = 100
EXPANSION_MAX = 100
RARITY_MAX = 50
CARD_NUMBER_MAX = 20
from pydantic import BaseModel, Field


class CardResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    expansion: str
    rarity: str
    card_number: str


class PaginatedCardsResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: List[CardResponse]


class CardCreate(BaseModel):
    # str_strip_whitespace: "   " se convierte en "" y se rechaza por min_length
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)

    name: str = Field(
        ..., min_length=1, max_length=NAME_MAX, description="Nombre de la carta"
    )
    expansion: str = Field(
        ...,
        min_length=1,
        max_length=EXPANSION_MAX,
        description="Expansión a la que pertenece la carta",
    )
    rarity: str = Field(
        ..., min_length=1, max_length=RARITY_MAX, description="Rareza de la carta"
    )
    card_number: str = Field(
        ...,
        min_length=1,
        max_length=CARD_NUMBER_MAX,
        description="Número de la carta en la expansión",
    )


class CardListResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total: int
    items: List[CardResponse]


class CardUpdate(BaseModel):
    model_config = ConfigDict(from_attributes=True, str_strip_whitespace=True)

    name: Optional[str] = Field(
        None, min_length=1, max_length=NAME_MAX, description="Nombre de la carta"
    )
    expansion: Optional[str] = Field(
        None,
        min_length=1,
        max_length=EXPANSION_MAX,
        description="Expansión a la que pertenece la carta",
    )
    rarity: Optional[str] = Field(
        None, min_length=1, max_length=RARITY_MAX, description="Rareza de la carta"
    )
    card_number: Optional[str] = Field(
        None,
        min_length=1,
        max_length=CARD_NUMBER_MAX,
        description="Número de la carta en la expansión",
    )
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field

NAME_MAX = 100
EXPANSION_MAX = 100
RARITY_MAX = 50
CARD_NUMBER_MAX = 20


class CardResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "name": "Charizard",
                "expansion": "Base Set",
                "rarity": "Holo Rare",
                "card_number": "4/102",
            }
        },
    )

    id: int
    name: str
    expansion: str
    rarity: str
    card_number: str


class PaginatedCardsResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "total": 1,
                "limit": 10,
                "offset": 0,
                "items": [
                    {
                        "id": 1,
                        "name": "Charizard",
                        "expansion": "Base Set",
                        "rarity": "Holo Rare",
                        "card_number": "4/102",
                    }
                ],
            }
        }
    )

    total: int
    limit: int
    offset: int
    items: List[CardResponse]


class CardCreate(BaseModel):
    # str_strip_whitespace: "   " se convierte en "" y se rechaza por min_length
    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "name": "Charizard",
                "expansion": "Base Set",
                "rarity": "Holo Rare",
                "card_number": "4/102",
            }
        },
    )

    name: str = Field(
        ...,
        min_length=1,
        max_length=NAME_MAX,
        description="Nombre de la carta",
        examples=["Charizard"],
    )
    expansion: str = Field(
        ...,
        min_length=1,
        max_length=EXPANSION_MAX,
        description="Expansión a la que pertenece la carta",
        examples=["Base Set"],
    )
    rarity: str = Field(
        ...,
        min_length=1,
        max_length=RARITY_MAX,
        description="Rareza de la carta",
        examples=["Holo Rare"],
    )
    card_number: str = Field(
        ...,
        min_length=1,
        max_length=CARD_NUMBER_MAX,
        description="Número de la carta en la expansión",
        examples=["4/102"],
    )


class CardListResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "total": 1,
                "items": [
                    {
                        "id": 1,
                        "name": "Charizard",
                        "expansion": "Base Set",
                        "rarity": "Holo Rare",
                        "card_number": "4/102",
                    }
                ],
            }
        },
    )

    total: int
    items: List[CardResponse]


class CardUpdate(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        json_schema_extra={
            "example": {
                "rarity": "Ultra Rare",
                "card_number": "4/102",
            }
        },
    )

    name: Optional[str] = Field(
        None,
        min_length=1,
        max_length=NAME_MAX,
        description="Nombre de la carta",
        examples=["Blastoise"],
    )
    expansion: Optional[str] = Field(
        None,
        min_length=1,
        max_length=EXPANSION_MAX,
        description="Expansión a la que pertenece la carta",
        examples=["Base Set"],
    )
    rarity: Optional[str] = Field(
        None,
        min_length=1,
        max_length=RARITY_MAX,
        description="Rareza de la carta",
        examples=["Holo Rare"],
    )
    card_number: Optional[str] = Field(
        None,
        min_length=1,
        max_length=CARD_NUMBER_MAX,
        description="Número de la carta en la expansión",
        examples=["2/102"],
    )

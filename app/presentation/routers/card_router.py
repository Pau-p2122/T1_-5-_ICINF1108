from fastapi import APIRouter, Depends, Query, status

from app.application.services.card_service import CardService
from app.presentation.dependencies import get_card_service, require_roles
from app.presentation.schemas.card_schemas import (
    CardCreate,
    CardResponse,
    CardUpdate,
    PaginatedCardsResponse,
)

router = APIRouter(tags=["Cards Catalog"])

admin_only = Depends(require_roles("admin"))


@router.post(
    "/",
    response_model=CardResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[admin_only],
)
def create_card(
    payload: CardCreate,
    service: CardService = Depends(get_card_service),
):
    """Crea una nueva carta en el catálogo general (solo admin)."""
    return service.create_card(payload)


@router.get("/", response_model=PaginatedCardsResponse)
def get_cards(
    skip: int = Query(0, ge=0, description="Registros a omitir", examples=[0]),
    limit: int = Query(
        10, ge=1, le=100, description="Registros por página", examples=[10]
    ),
    search: str | None = Query(
        None, description="Filtrar por nombre", examples=["Charizard"]
    ),
    expansion: str | None = Query(
        None, description="Filtrar por expansión", examples=["Base Set"]
    ),
    rarity: str | None = Query(
        None, description="Filtrar por rareza", examples=["Holo Rare"]
    ),
    sort_by: str = Query(
        "id",
        description="id, name, expansion, rarity o card_number",
        examples=["name"],
    ),
    sort_order: str = Query(
        "asc", pattern="^(asc|desc)$", examples=["asc"]
    ),
    service: CardService = Depends(get_card_service),
):
    """Lista cartas con paginación (total, limit, offset, items), filtros y orden (público)."""
    return service.get_filtered_cards(
        skip=skip,
        limit=limit,
        search=search,
        expansion=expansion,
        rarity=rarity,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get("/{card_id}", response_model=CardResponse)
def get_card_by_id(
    card_id: int,
    service: CardService = Depends(get_card_service),
):
    """Detalle de una carta según su ID (público)."""
    return service.get_card_by_id(card_id)


@router.put(
    "/{card_id}", response_model=CardResponse, dependencies=[admin_only]
)
def update_card(
    card_id: int,
    payload: CardUpdate,
    service: CardService = Depends(get_card_service),
):
    """Actualiza una carta existente (solo admin)."""
    return service.update_card(card_id, payload)


@router.delete(
    "/{card_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[admin_only],
)
def delete_card(
    card_id: int,
    service: CardService = Depends(get_card_service),
):
    """Elimina una carta del catálogo (solo admin)."""
    service.delete_card(card_id)
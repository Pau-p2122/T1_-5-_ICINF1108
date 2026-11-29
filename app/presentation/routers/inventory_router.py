from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.application.services.inventory_service import (
    add_card_to_inventory_service,
    delete_inventory_item_service,
    get_user_inventory_service,
    update_inventory_item_service,
)
from app.domain.exceptions.auth_exceptions import PermissionDeniedError
from app.infrastructure.database import get_db
from app.presentation.dependencies import get_current_user
from app.presentation.schemas.inventory_schemas import (
    UserInventoryAdd,
    UserInventoryItemResponse,
    UserInventoryResponse,
    UserInventoryUpdate,
)

router = APIRouter(tags=["User Inventory"])


@router.post(
    "/",
    response_model=UserInventoryItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_card_to_inventory(
    payload: UserInventoryAdd,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Añade una carta al inventario del usuario autenticado."""
    return add_card_to_inventory_service(
        db=db, user_id=current_user.id, data=payload
    )


# Debe ir antes de "/{user_id}" para que "me" no se interprete como un id
@router.get("/me", response_model=UserInventoryResponse)
def get_my_inventory(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Inventario completo del usuario autenticado."""
    return get_user_inventory_service(db=db, user_id=current_user.id)


@router.get("/{user_id}", response_model=UserInventoryResponse)
def get_user_inventory(
    user_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Inventario de un usuario. Solo el dueño o un admin."""
    if user_id != current_user.id and current_user.role != "admin":
        raise PermissionDeniedError(
            "No puedes ver el inventario de otro usuario."
        )
    return get_user_inventory_service(db=db, user_id=user_id)


@router.patch("/{item_id}", response_model=UserInventoryItemResponse)
def update_inventory_item(
    item_id: int,
    payload: UserInventoryUpdate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualiza la condición o la disponibilidad de una carta del inventario."""
    return update_inventory_item_service(
        db=db, item_id=item_id, actor=current_user, data=payload
    )


@router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_inventory_item(
    item_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Elimina una carta del inventario (dueño o admin)."""
    delete_inventory_item_service(db=db, item_id=item_id, actor=current_user)
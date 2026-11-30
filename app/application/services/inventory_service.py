from sqlalchemy.orm import Session

from app.domain.exceptions.auth_exceptions import PermissionDeniedError
from app.domain.exceptions.business_exceptions import BusinessException
from app.infrastructure.repositories.inventory_repository import InventoryRepository


def _require_user(repo: InventoryRepository, user_id: int) -> None:
    if not repo.check_user_exists(user_id):
        raise BusinessException("El usuario no existe.", 404, "USER_NOT_FOUND")


def _get_item_for_actor(repo: InventoryRepository, item_id: int, actor, action: str):
    """Devuelve la carta del inventario si existe y el actor es su dueño o admin."""
    item = repo.get_item(item_id)
    if item is None:
        raise BusinessException(
            "La carta no existe en el inventario.", 404, "INVENTORY_ITEM_NOT_FOUND"
        )
    if item.user_id != actor.id and actor.role != "admin":
        raise PermissionDeniedError(
            f"No puedes {action} el inventario de otro usuario."
        )
    return item


def add_card_to_inventory_service(db: Session, user_id: int, data):
    """
    Agrega una carta del catálogo al inventario personal de un usuario usando el repositorio.
    """
    repo = InventoryRepository(db)

    _require_user(repo, user_id)
    if not repo.check_card_exists(data.card_id):
        raise BusinessException(
            "La carta especificada no existe en el catálogo general.",
            404,
            "CARD_NOT_FOUND",
        )

    return repo.add_to_inventory(user_id, data)


def get_user_inventory_service(db: Session, user_id: int):
    """
    Obtiene el inventario completo de cartas de un usuario con su conteo total usando el repositorio.
    """
    repo = InventoryRepository(db)
    _require_user(repo, user_id)
    items = repo.get_by_user_id(user_id)

    return {"user_id": user_id, "total_items": len(items), "items": items}


def update_inventory_item_service(db: Session, item_id: int, actor, data):
    """Actualiza condición y/o disponibilidad de una carta del inventario (PATCH)."""
    repo = InventoryRepository(db)
    item = _get_item_for_actor(repo, item_id, actor, "modificar")

    changes = {
        field: value
        for field, value in data.model_dump(exclude_unset=True).items()
        if value is not None
    }
    if not changes:
        raise BusinessException(
            "Debes enviar al menos un campo para actualizar.", 400, "EMPTY_UPDATE"
        )
    return repo.update_item(item, changes)


def delete_inventory_item_service(db: Session, item_id: int, actor) -> None:
    """Elimina una carta del inventario, salvo que esté en un intercambio pendiente."""
    repo = InventoryRepository(db)
    item = _get_item_for_actor(repo, item_id, actor, "eliminar cartas del")

    if repo.is_in_pending_trade(item_id):
        raise BusinessException(
            "La carta está en un intercambio pendiente y no se puede eliminar.",
            409,
            "ITEM_IN_PENDING_TRADE",
        )
    repo.delete_item(item)

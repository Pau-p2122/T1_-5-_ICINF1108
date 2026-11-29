from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.infrastructure.repositories.trade_repository import TradeRepository
from app.presentation.schemas.trade_schemas import TradeOfferCreate


def _get_trade_or_404(
    repo: TradeRepository, trade_id: int, for_update: bool = False
):
    trade = repo.get_by_id(trade_id, for_update=for_update)
    if not trade:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="La oferta de intercambio no existe.",
        )
    return trade


def _ensure_participant(trade, user_id: int) -> None:
    if user_id not in (trade.sender_id, trade.receiver_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para acceder a este intercambio.",
        )


def create_trade_offer(db: Session, sender_id: int, offer_data: TradeOfferCreate):
    if offer_data.receiver_id == sender_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No puedes crear una propuesta de intercambio contigo mismo.",
        )

    if not offer_data.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes incluir al menos un ítem en la propuesta de intercambio.",
        )

    repo = TradeRepository(db)

    try:
        receiver = repo.get_user_by_id(offer_data.receiver_id)
        if not receiver:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El usuario receptor no existe.",
            )

        seen_item_ids: set[int] = set()
        items_to_create: list[dict] = []
        for item in offer_data.items:
            if item.inventory_item_id in seen_item_ids:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"El ítem de inventario con ID {item.inventory_item_id} "
                        "está duplicado en la propuesta de intercambio."
                    ),
                )
            seen_item_ids.add(item.inventory_item_id)

            inventory_item = repo.get_inventory_item_by_id(item.inventory_item_id)
            if not inventory_item:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El ítem de inventario con ID {item.inventory_item_id} no existe.",
                )

            expected_owner_id = (
                sender_id if item.is_offered_by_sender else offer_data.receiver_id
            )
            if inventory_item.user_id != expected_owner_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=(
                        f"El ítem de inventario con ID {item.inventory_item_id} "
                        "no pertenece al usuario esperado."
                    ),
                )

            if not inventory_item.is_for_trade:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"El ítem de inventario con ID {item.inventory_item_id} "
                        "no está disponible para intercambio."
                    ),
                )

            items_to_create.append(
                {
                    "inventory_item_id": item.inventory_item_id,
                    "is_offered_by_sender": item.is_offered_by_sender,
                }
            )

        created_at = datetime.now(timezone.utc).isoformat()
        offer = repo.create_offer(
            sender_id=sender_id,
            receiver_id=offer_data.receiver_id,
            created_at=created_at,
            items_data=items_to_create,
        )
        db.commit()
        db.refresh(offer)
        return offer
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


def list_trades_service(
    db: Session,
    current_user_id: int,
    status_filter: str | None = None,
):
    repo = TradeRepository(db)
    return repo.list_for_user(user_id=current_user_id, status_filter=status_filter)


def get_trade_by_id_service(db: Session, trade_id: int, current_user_id: int):
    repo = TradeRepository(db)
    trade = _get_trade_or_404(repo, trade_id)
    _ensure_participant(trade, current_user_id)
    return trade


def accept_trade_service(db: Session, trade_id: int, current_user_id: int):
    repo = TradeRepository(db)

    try:
        trade = _get_trade_or_404(repo, trade_id, for_update=True)

        if trade.receiver_id != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para aceptar este intercambio.",
            )

        if trade.status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El intercambio ya se encuentra en estado: {trade.status}",
            )

        transfers: list[tuple] = []
        for item in trade.items:
            inventory_item = repo.get_inventory_item_by_id(
                item.inventory_item_id, for_update=True
            )
            if not inventory_item:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"El ítem de inventario con ID {item.inventory_item_id} ya no existe.",
                )

            expected_owner_id = (
                trade.sender_id if item.is_offered_by_sender else trade.receiver_id
            )
            if inventory_item.user_id != expected_owner_id:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        f"El ítem de inventario con ID {item.inventory_item_id} "
                        "ya no pertenece al propietario correspondiente."
                    ),
                )

            if not inventory_item.is_for_trade:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=(
                        f"El ítem de inventario con ID {item.inventory_item_id} "
                        "ya no está disponible para intercambio."
                    ),
                )

            new_owner_id = (
                trade.receiver_id if item.is_offered_by_sender else trade.sender_id
            )
            transfers.append((inventory_item, new_owner_id))

        for inventory_item, new_owner_id in transfers:
            inventory_item.user_id = new_owner_id

        trade.status = "ACCEPTED"
        repo.save_changes()
        db.commit()
        db.refresh(trade)
        return {
            "message": "¡Intercambio aceptado con éxito y cartas transferidas!",
            "trade_id": trade.id,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


def reject_trade_service(db: Session, trade_id: int, current_user_id: int):
    repo = TradeRepository(db)

    try:
        trade = _get_trade_or_404(repo, trade_id, for_update=True)

        if trade.receiver_id != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo el usuario receptor puede rechazar este intercambio.",
            )

        if trade.status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El intercambio ya se encuentra en estado: {trade.status}",
            )

        trade.status = "REJECTED"
        repo.save_changes()
        db.commit()
        db.refresh(trade)
        return {
            "message": "Intercambio rechazado.",
            "trade_id": trade.id,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise


def cancel_trade_service(db: Session, trade_id: int, current_user_id: int):
    repo = TradeRepository(db)

    try:
        trade = _get_trade_or_404(repo, trade_id, for_update=True)

        if trade.sender_id != current_user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo el usuario emisor puede cancelar este intercambio.",
            )

        if trade.status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"El intercambio ya se encuentra en estado: {trade.status}",
            )

        trade.status = "CANCELLED"
        repo.save_changes()
        db.commit()
        db.refresh(trade)
        return {
            "message": "Intercambio cancelado.",
            "trade_id": trade.id,
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception:
        db.rollback()
        raise
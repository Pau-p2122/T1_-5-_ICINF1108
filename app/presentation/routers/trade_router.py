from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.application.services.trade_service import (
    accept_trade_service,
    cancel_trade_service,
    create_trade_offer,
    get_trade_by_id_service,
    list_trades_service,
    reject_trade_service,
)
from app.infrastructure.database import get_db
from app.presentation.dependencies import get_current_user
from app.presentation.schemas.trade_schemas import TradeOfferCreate, TradeOfferResponse

router = APIRouter()

ERR_401 = {"description": "No autenticado"}
ERR_400 = {"description": "Regla de intercambio inválida"}
ERR_403 = {"description": "Sin permisos"}
ERR_404 = {"description": "No encontrado"}
ERR_409 = {"description": "Conflicto de estado o propiedad"}


@router.get(
    "/",
    response_model=list[TradeOfferResponse],
    summary="Listar intercambios",
    responses={401: ERR_401},
)
def list_trades(
    trade_status: str | None = Query(
        default=None, description="Estado: PENDING, ACCEPTED, REJECTED, CANCELLED"
    ),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return list_trades_service(
        db=db, current_user_id=current_user.id, status_filter=trade_status
    )


@router.get(
    "/{trade_id}",
    response_model=TradeOfferResponse,
    summary="Obtener intercambio",
    responses={401: ERR_401, 403: ERR_403, 404: ERR_404},
)
def get_trade_by_id(
    trade_id: int, current_user=Depends(get_current_user), db: Session = Depends(get_db)
):
    return get_trade_by_id_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )


@router.post(
    "/",
    response_model=TradeOfferResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear intercambio",
    responses={400: ERR_400, 401: ERR_401, 403: ERR_403, 404: ERR_404},
)
def create_trade(
    offer_data: TradeOfferCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return create_trade_offer(db=db, sender_id=current_user.id, offer_data=offer_data)


@router.post(
    "/{trade_id}/accept",
    summary="Aceptar intercambio",
    responses={400: ERR_400, 401: ERR_401, 403: ERR_403, 404: ERR_404, 409: ERR_409},
)
def accept_trade(
    trade_id: int, current_user=Depends(get_current_user), db: Session = Depends(get_db)
):
    return accept_trade_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )


@router.post(
    "/{trade_id}/reject",
    summary="Rechazar intercambio",
    responses={400: ERR_400, 401: ERR_401, 403: ERR_403, 404: ERR_404},
)
def reject_trade(
    trade_id: int, current_user=Depends(get_current_user), db: Session = Depends(get_db)
):
    return reject_trade_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )


@router.post(
    "/{trade_id}/cancel",
    summary="Cancelar intercambio",
    responses={400: ERR_400, 401: ERR_401, 403: ERR_403, 404: ERR_404},
)
def cancel_trade(
    trade_id: int, current_user=Depends(get_current_user), db: Session = Depends(get_db)
):
    return cancel_trade_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )

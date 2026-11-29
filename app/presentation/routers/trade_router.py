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
from app.presentation.schemas.trade_schemas import (
    TradeActionResponse,
    TradeOfferCreate,
    TradeOfferResponse,
)

router = APIRouter(tags=["Trades"])


@router.post(
    "/",
    response_model=TradeOfferResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear propuesta de intercambio",
    description="Crea una oferta de intercambio entre el usuario autenticado (emisor) y otro usuario (receptor).",
)
def create_trade(
    offer_data: TradeOfferCreate,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Crea una propuesta de intercambio. El emisor es el usuario autenticado."""
    return create_trade_offer(
        db=db, sender_id=current_user.id, offer_data=offer_data
    )


@router.get(
    "/",
    response_model=list[TradeOfferResponse],
    summary="Listar intercambios del usuario",
    description="Lista las propuestas de intercambio donde participa el usuario autenticado, con filtro opcional por estado.",
)
def list_trades(
    trade_status: str | None = Query(
        default=None,
        pattern="^(PENDING|ACCEPTED|REJECTED|CANCELLED)$",
        description="Filtra por estado: PENDING, ACCEPTED, REJECTED o CANCELLED",
    ),
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Lista los intercambios enviados o recibidos por el usuario autenticado."""
    return list_trades_service(
        db=db,
        current_user_id=current_user.id,
        status_filter=trade_status,
    )


@router.get(
    "/{trade_id}",
    response_model=TradeOfferResponse,
    summary="Consultar intercambio por ID",
    description="Obtiene el detalle de una oferta de intercambio si el usuario autenticado es emisor o receptor.",
)
def get_trade_by_id(
    trade_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Consulta una oferta de intercambio específica por ID."""
    return get_trade_by_id_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )


@router.post(
    "/{trade_id}/accept",
    response_model=TradeActionResponse,
    summary="Aceptar intercambio",
    description="Permite al receptor autenticado aceptar una oferta pendiente y transferir las cartas.",
)
def accept_trade(
    trade_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permite al receptor autenticado aceptar una propuesta pendiente."""
    return accept_trade_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )


@router.post(
    "/{trade_id}/reject",
    response_model=TradeActionResponse,
    summary="Rechazar intercambio",
    description="Permite al receptor autenticado rechazar una oferta de intercambio pendiente.",
)
def reject_trade(
    trade_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permite al receptor autenticado rechazar una propuesta pendiente."""
    return reject_trade_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )


@router.post(
    "/{trade_id}/cancel",
    response_model=TradeActionResponse,
    summary="Cancelar intercambio",
    description="Permite al emisor autenticado cancelar su propia oferta de intercambio pendiente.",
)
def cancel_trade(
    trade_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permite al emisor autenticado cancelar una propuesta pendiente."""
    return cancel_trade_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )

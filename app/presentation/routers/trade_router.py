from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.application.services.trade_service import (
    accept_trade_service,
    create_trade_offer,
)
from app.infrastructure.database import get_db
from app.presentation.dependencies import get_current_user
from app.presentation.schemas.trade_schemas import (
    TradeOfferCreate,
    TradeOfferResponse,
)

router = APIRouter()


@router.post(
    "/", response_model=TradeOfferResponse, status_code=status.HTTP_201_CREATED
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


@router.post("/{trade_id}/accept")
def accept_trade(
    trade_id: int,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Permite al receptor autenticado aceptar una propuesta pendiente."""
    return accept_trade_service(
        db=db, trade_id=trade_id, current_user_id=current_user.id
    )
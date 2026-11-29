from fastapi import Depends
from sqlalchemy.orm import Session

from app.application.services.card_service import CardService
from app.infrastructure.database import get_db
from app.infrastructure.repositories.card_repository import CardRepository


def get_card_service(
    db: Session = Depends(get_db),
) -> CardService:
    repository = CardRepository(db)
    return CardService(repository)
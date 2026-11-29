from datetime import datetime

from sqlalchemy.orm import Session

from app.infrastructure.models.orm_models import RefreshTokenModel


class RefreshTokenRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self, user_id: int, token_hash: str, family_id: str, expires_at: datetime
    ):
        token = RefreshTokenModel(
            user_id=user_id,
            token_hash=token_hash,
            family_id=family_id,
            expires_at=expires_at,
        )
        self.db.add(token)
        self.db.commit()
        self.db.refresh(token)
        return token

    def get_by_hash(self, token_hash: str):
        return (
            self.db.query(RefreshTokenModel)
            .filter(RefreshTokenModel.token_hash == token_hash)
            .first()
        )

    def mark_used(self, token, when: datetime) -> None:
        token.used_at = when
        self.db.commit()

    def revoke_family(self, family_id: str, when: datetime) -> None:
        self.db.query(RefreshTokenModel).filter(
            RefreshTokenModel.family_id == family_id,
            RefreshTokenModel.revoked_at.is_(None),
        ).update({"revoked_at": when}, synchronize_session=False)
        self.db.commit()

    def revoke_all_for_user(self, user_id: int, when: datetime) -> None:
        self.db.query(RefreshTokenModel).filter(
            RefreshTokenModel.user_id == user_id,
            RefreshTokenModel.revoked_at.is_(None),
        ).update({"revoked_at": when}, synchronize_session=False)
        self.db.commit()
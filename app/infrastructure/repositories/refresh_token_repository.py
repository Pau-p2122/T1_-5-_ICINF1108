from datetime import datetime

from sqlalchemy.orm import Session

from app.infrastructure.models.orm_models import RefreshTokenModel


class RefreshTokenRepository:
    def __init__(self, db: Session):
        self.db = db

    def commit(self) -> None:
        self.db.commit()

    def create(
        self,
        user_id: int,
        token_hash: str,
        family_id: str,
        expires_at: datetime,
        commit: bool = True,
    ):
        token = RefreshTokenModel(
            user_id=user_id,
            token_hash=token_hash,
            family_id=family_id,
            expires_at=expires_at,
        )
        self.db.add(token)
        if commit:
            self.db.commit()
            self.db.refresh(token)
        return token

    def get_by_hash(self, token_hash: str):
        return (
            self.db.query(RefreshTokenModel)
            .filter(RefreshTokenModel.token_hash == token_hash)
            .first()
        )

    def claim_for_rotation(self, token_id: int, when: datetime) -> bool:
        """
        Marca el token como usado SOLO si sigue sin usar y sin revocar.
        Es una única sentencia UPDATE, así que si dos peticiones llegan a la vez
        con el mismo token, solo una recibe True. No hace commit.
        """
        updated = (
            self.db.query(RefreshTokenModel)
            .filter(
                RefreshTokenModel.id == token_id,
                RefreshTokenModel.used_at.is_(None),
                RefreshTokenModel.revoked_at.is_(None),
            )
            .update({"used_at": when}, synchronize_session=False)
        )
        return updated == 1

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

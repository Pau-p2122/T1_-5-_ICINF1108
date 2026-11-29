from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.application.services.card_service import CardService
from app.domain.exceptions.auth_exceptions import (
    AuthenticationError,
    PermissionDeniedError,
)
from app.infrastructure.database import get_db
from app.infrastructure.repositories.card_repository import CardRepository
from app.infrastructure.repositories.user_repository import UserRepository
from app.security.tokens import TokenError, decode_access_token

# auto_error=False para devolver nuestro propio 401 con el formato uniforme
bearer_scheme = HTTPBearer(auto_error=False)


def get_card_service(
    db: Session = Depends(get_db),
) -> CardService:
    repository = CardRepository(db)
    return CardService(repository)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    if credentials is None:
        raise AuthenticationError()

    try:
        payload = decode_access_token(credentials.credentials)
    except TokenError:
        raise AuthenticationError("Token inválido o vencido.", "INVALID_TOKEN")

    user = UserRepository(db).get_by_id(int(payload["sub"]))
    if user is None:
        raise AuthenticationError(
            "El usuario del token ya no existe.", "INVALID_TOKEN"
        )

    # Si cambió la contraseña (token_version subió), los access tokens
    # anteriores dejan de servir al instante, aunque no hayan vencido.
    if payload["tv"] != user.token_version:
        raise AuthenticationError(
            "La sesión ya no es válida. Inicia sesión de nuevo.", "TOKEN_REVOKED"
        )
    return user


def require_roles(*allowed_roles: str):
    """Uso: Depends(require_roles("admin"))"""

    def checker(user=Depends(get_current_user)):
        if user.role not in allowed_roles:
            raise PermissionDeniedError()
        return user

    return checker
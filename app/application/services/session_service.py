import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.domain.exceptions.auth_exceptions import AuthenticationError
from app.infrastructure.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.infrastructure.repositories.user_repository import UserRepository
from app.security.refresh_tokens import (
    REFRESH_TOKEN_DAYS,
    generate_refresh_token,
    hash_refresh_token,
)


def _as_utc(value: datetime) -> datetime:
    # SQLite devuelve las fechas sin zona horaria
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _reuse_error() -> AuthenticationError:
    return AuthenticationError(
        "Sesión revocada por seguridad. Inicia sesión de nuevo.",
        "REFRESH_TOKEN_REUSED",
    )


class SessionService:
    def __init__(self, db: Session):
        self.tokens = RefreshTokenRepository(db)
        self.users = UserRepository(db)

    def _issue(self, user_id: int, family_id: str, commit: bool = True) -> str:
        plain = generate_refresh_token()
        expires_at = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_DAYS)
        self.tokens.create(
            user_id,
            hash_refresh_token(plain),
            family_id,
            expires_at,
            commit=commit,
        )
        return plain

    def start(self, user) -> str:
        """Inicia una sesión nueva (una familia nueva de refresh tokens)."""
        return self._issue(user.id, uuid.uuid4().hex)

    def rotate(self, plain: str | None):
        if not plain:
            raise AuthenticationError(
                "Falta el refresh token.", "MISSING_REFRESH_TOKEN"
            )

        stored = self.tokens.get_by_hash(hash_refresh_token(plain))
        if stored is None:
            raise AuthenticationError(
                "Refresh token inválido.", "INVALID_REFRESH_TOKEN"
            )

        now = datetime.now(timezone.utc)

        # Un token ya usado o revocado que vuelve a aparecer es señal de robo:
        # se revoca toda la sesión.
        if stored.used_at is not None or stored.revoked_at is not None:
            self.tokens.revoke_family(stored.family_id, now)
            raise _reuse_error()

        if _as_utc(stored.expires_at) <= now:
            raise AuthenticationError("Refresh token vencido.", "EXPIRED_REFRESH_TOKEN")

        user = self.users.get_by_id(stored.user_id)
        if user is None:
            raise AuthenticationError("Usuario inexistente.", "INVALID_REFRESH_TOKEN")

        # Paso atómico: solo una petición puede "ganar" este token. Si otra lo
        # usó entre la lectura de arriba y este punto, se trata como reutilización.
        if not self.tokens.claim_for_rotation(stored.id, now):
            self.tokens.revoke_family(stored.family_id, now)
            raise _reuse_error()

        # Marcar el viejo y crear el nuevo van en un solo commit: nunca queda
        # un token gastado sin su reemplazo.
        new_plain = self._issue(user.id, stored.family_id, commit=False)
        self.tokens.commit()
        return user, new_plain

    def logout(self, plain: str | None) -> None:
        if not plain:
            return
        stored = self.tokens.get_by_hash(hash_refresh_token(plain))
        if stored is not None:
            self.tokens.revoke_family(stored.family_id, datetime.now(timezone.utc))

    def logout_all(self, user_id: int) -> None:
        self.tokens.revoke_all_for_user(user_id, datetime.now(timezone.utc))

import logging
import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Callable, Dict, List, Optional, Tuple

import jwt
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.domain.exceptions.business_exceptions import BusinessException
from app.infrastructure.models.orm_models import (
    ConsumedResetTokenModel,
    RefreshTokenModel,
    UserModel,
)
from app.security.passwords import hash_password, verify_password
from app.security.tokens import ISSUER, _secret

logger = logging.getLogger(__name__)

RESET_TOKEN_EXPIRE_MINUTES = 15
RESET_TOKEN_PURPOSE = "password_reset"
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
MAX_RECOVERY_REQUESTS = 3
RATE_LIMIT_WINDOW_SECONDS = 60

GENERIC_RECOVERY_MESSAGE = (
    "Si el correo está registrado, recibirás instrucciones para restablecer tu contraseña."
)

ResetTokenSender = Callable[[str, str], None]


def _default_reset_token_sender(email: str, token: str) -> None:
    """Entrega el token de recuperación a través del canal configurado (log/servicio externo)."""
    logger.info("Password reset token dispatched for %s (len=%d)", email, len(token))


def create_password_reset_jwt(
    user_id: int,
    token_version: int,
    expires_minutes: int = RESET_TOKEN_EXPIRE_MINUTES,
) -> Tuple[str, dict]:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "purpose": RESET_TOKEN_PURPOSE,
        "token_version": token_version,
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=expires_minutes)).timestamp()),
        "iss": ISSUER,
    }
    token = jwt.encode(payload, _secret(), algorithm=ALGORITHM)
    return token, payload


def decode_password_reset_jwt(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            _secret(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub", "jti", "iss"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise BusinessException(
            "El token de recuperación está vencido o ha expirado."
        ) from exc
    except jwt.InvalidSignatureError as exc:
        raise BusinessException("Firma del token de recuperación inválida.") from exc
    except jwt.InvalidIssuerError as exc:
        raise BusinessException("Emisor del token de recuperación inválido.") from exc
    except jwt.PyJWTError as exc:
        raise BusinessException("Token de recuperación inválido.") from exc

    if payload.get("purpose") != RESET_TOKEN_PURPOSE:
        raise BusinessException("El token no tiene permiso para restablecer contraseña.")

    if not payload.get("sub") or not payload.get("jti"):
        raise BusinessException("El token está incompleto.")

    return payload


class AuthService:
    def __init__(
        self,
        db: Session,
        request_history: Optional[Dict[str, List[float]]] = None,
        reset_token_sender: Optional[ResetTokenSender] = None,
    ):
        self.db = db
        self._request_history: Dict[str, List[float]] = (
            request_history if request_history is not None else {}
        )
        self._reset_token_sender: ResetTokenSender = (
            reset_token_sender or _default_reset_token_sender
        )

    def _check_rate_limit(self, key: str) -> None:
        now_ts = datetime.now(timezone.utc).timestamp()
        recent = [
            ts
            for ts in self._request_history.get(key, [])
            if now_ts - ts < RATE_LIMIT_WINDOW_SECONDS
        ]
        if len(recent) >= MAX_RECOVERY_REQUESTS:
            raise BusinessException(
                "Has excedido el límite de solicitudes de recuperación. Intenta más tarde."
            )
        recent.append(now_ts)
        self._request_history[key] = recent

    def request_password_reset(self, email: str) -> dict:
        normalized_email = email.strip().lower()
        self._check_rate_limit(normalized_email)

        user = (
            self.db.query(UserModel)
            .filter(UserModel.email == normalized_email)
            .first()
        )
        reset_token: Optional[str] = None
        if user:
            reset_token, _ = create_password_reset_jwt(
                user_id=user.id,
                token_version=user.token_version,
            )
            self._reset_token_sender(user.email, reset_token)

        return {
            "message": GENERIC_RECOVERY_MESSAGE,
            "reset_token": reset_token,
        }

    def reset_password(
        self, token: str, new_password: str, target_user_id: Optional[int] = None
    ) -> dict:
        payload = decode_password_reset_jwt(token)
        jti = payload["jti"]
        token_user_id = int(payload["sub"])
        token_version = payload.get("token_version")

        if target_user_id is not None and target_user_id != token_user_id:
            raise BusinessException("El token no autoriza modificar otra cuenta.")

        already_used = (
            self.db.query(ConsumedResetTokenModel)
            .filter(ConsumedResetTokenModel.jti == jti)
            .first()
        )
        if already_used:
            raise BusinessException("Este token de recuperación ya fue utilizado.")

        user = self.db.query(UserModel).filter(UserModel.id == token_user_id).first()
        if not user:
            raise BusinessException("Cuenta no válida para restablecer contraseña.")

        if token_version is not None and user.token_version != token_version:
            raise BusinessException(
                "El token ya fue invalidado por un cambio de contraseña anterior."
            )

        now = datetime.now(timezone.utc)
        expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)

        user.password_hash = hash_password(new_password)
        user.token_version += 1
        user.password_changed_at = now

        # Cierra todas las sesiones: sus refresh tokens dejan de servir.
        # Va en el mismo commit que el cambio de clave, así es atómico.
        self.db.query(RefreshTokenModel).filter(
            RefreshTokenModel.user_id == user.id,
            RefreshTokenModel.revoked_at.is_(None),
        ).update({"revoked_at": now}, synchronize_session=False)

        consumed = ConsumedResetTokenModel(
            jti=jti,
            user_id=user.id,
            expires_at=expires_at,
            used_at=now,
        )
        self.db.add(consumed)
        try:
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise BusinessException(
                "Este token de recuperación ya fue utilizado."
            ) from exc
        self.db.refresh(user)

        return {
            "message": "Contraseña actualizada correctamente. Las sesiones y tokens anteriores fueron invalidados.",
            "user_id": user.id,
        }
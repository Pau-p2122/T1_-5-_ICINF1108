import os
import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple

import jwt
from dotenv import load_dotenv
from sqlalchemy.orm import Session

from app.application.services.session_service import SessionService
from app.domain.exceptions.business_exceptions import BusinessException
from app.infrastructure.models.orm_models import ConsumedResetTokenModel, UserModel
from app.security.passwords import (
    MIN_PASSWORD_LENGTH,
    hash_password,
    needs_rehash,
    verify_password,
)

load_dotenv()

ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ISSUER = "tcg-marketplace"
RESET_PURPOSE = "password_reset"
RESET_TOKEN_EXPIRE_MINUTES = int(os.getenv("RESET_TOKEN_EXPIRE_MINUTES", "15"))
MAX_RECOVERY_REQUESTS = 3
RATE_LIMIT_WINDOW_SECONDS = 60

GENERIC_RECOVERY_MESSAGE = (
    "Si el correo está registrado, recibirás instrucciones para restablecer tu contraseña."
)


def _reset_secret() -> str:
    secret = os.getenv("SECRET_KEY") or os.getenv("JWT_SECRET_KEY")
    if not secret:
        raise RuntimeError("Falta SECRET_KEY (o JWT_SECRET_KEY) en el entorno.")
    return secret


def create_password_reset_jwt(
    user_id: int,
    token_version: int,
    expires_minutes: int = RESET_TOKEN_EXPIRE_MINUTES,
) -> Tuple[str, dict]:
    now = datetime.now(timezone.utc)
    exp = now + timedelta(minutes=expires_minutes)
    payload = {
        "sub": str(user_id),
        "purpose": RESET_PURPOSE,
        "token_version": token_version,
        "iss": ISSUER,
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": exp,
    }
    token = jwt.encode(payload, _reset_secret(), algorithm=ALGORITHM)
    return token, payload


def decode_password_reset_jwt(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            _reset_secret(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub", "iss"]},
        )
    except jwt.PyJWTError as exc:
        raise BusinessException(
            "Token de recuperación inválido o vencido."
        ) from exc

    if payload.get("purpose") != RESET_PURPOSE:
        raise BusinessException(
            "El token no tiene permiso para restablecer contraseña."
        )

    if not payload.get("sub") or not payload.get("jti"):
        raise BusinessException("El token está incompleto.")

    return payload


class AuthService:
    def __init__(
        self,
        db: Session,
        request_history: Optional[Dict[str, List[float]]] = None,
    ):
        self.db = db
        self.sessions = SessionService(db)
        self._request_history: Dict[str, List[float]] = (
            request_history if request_history is not None else {}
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

        return {
            "message": GENERIC_RECOVERY_MESSAGE,
            "reset_token": reset_token,
        }

    def reset_password(
        self,
        token: str,
        new_password: str,
        target_user_id: Optional[int] = None,
    ) -> dict:
        if len(new_password) < MIN_PASSWORD_LENGTH:
            raise BusinessException(
                f"La nueva contraseña debe tener al menos {MIN_PASSWORD_LENGTH} caracteres."
            )

        payload = decode_password_reset_jwt(token)
        jti = payload["jti"]
        token_user_id = int(payload["sub"])
        token_version = payload.get("token_version")

        if target_user_id is not None and target_user_id != token_user_id:
            raise BusinessException(
                "El token no autoriza modificar otra cuenta."
            )

        already_used = (
            self.db.query(ConsumedResetTokenModel)
            .filter(ConsumedResetTokenModel.jti == jti)
            .first()
        )
        if already_used:
            raise BusinessException(
                "Este token de recuperación ya fue utilizado."
            )

        user = (
            self.db.query(UserModel)
            .filter(UserModel.id == token_user_id)
            .first()
        )
        if not user:
            raise BusinessException(
                "Cuenta no válida para restablecer contraseña."
            )

        if token_version is not None and user.token_version != token_version:
            raise BusinessException(
                "El token ya fue invalidado por un cambio de contraseña anterior."
            )

        try:
            now = datetime.now(timezone.utc)
            expires_at = datetime.fromtimestamp(payload["exp"], tz=timezone.utc)

            user.password_hash = hash_password(new_password)
            user.token_version += 1
            user.password_changed_at = now

            consumed = ConsumedResetTokenModel(
                jti=jti,
                user_id=user.id,
                expires_at=expires_at,
                used_at=now,
            )
            self.db.add(consumed)
            self.sessions.logout_all(user.id)
            self.db.commit()
            self.db.refresh(user)
        except Exception:
            self.db.rollback()
            raise

        return {
            "message": "Contraseña actualizada correctamente. Las sesiones y tokens anteriores fueron invalidados.",
            "user_id": user.id,
        }

    def verify_user_password(self, user: UserModel, plain_password: str) -> bool:
        if not verify_password(plain_password, user.password_hash):
            return False
        if needs_rehash(user.password_hash):
            user.password_hash = hash_password(plain_password)
            self.db.commit()
            self.db.refresh(user)
        return True
```[cite: 17, 19, 20, 22]

### Puntos para coordinar con Asher y el equipo
* **Nombre de variable del secreto JWT:** hoy `tokens.py` usa `SECRET_KEY` y `auth_service.py` miraba `JWT_SECRET_KEY`[cite: 19, 20]; en `_reset_secret()` aceptamos ambos sin caer en un valor por defecto inseguro, pero conviene dejar un solo nombre estándar en `.env` y CI.
* **`token_version` en access token:** si Asher valida `token_version` también en `tokens.py` / `dependencies.py` para invalidar access tokens al instante tras cambiar contraseña, asegúrense de incluir `"token_version": user.token_version` al emitir el access token y compararlo con `user.token_version`.

¿Revisamos `credentials_service.py` y `dependencies.py` en el siguiente paso para ver cómo se integra esto con el resto del flujo?

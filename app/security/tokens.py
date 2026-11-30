import os
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from dotenv import load_dotenv

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "15"))

ISSUER = "tcg-marketplace"
ACCESS_PURPOSE = "access"


class TokenError(Exception):
    """El token es inválido, está vencido o no es de tipo access."""


def _secret() -> str:
    if not SECRET_KEY:
        raise RuntimeError("Falta SECRET_KEY en el archivo .env")
    return SECRET_KEY


def create_access_token(user_id: int, role: str, token_version: int = 1) -> str:
    """El claim "tv" lleva la versión de sesión del usuario (users.token_version)."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "tv": token_version,
        "purpose": ACCESS_PURPOSE,
        "iss": ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=ACCESS_TOKEN_MINUTES),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, _secret(), algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(
            token,
            _secret(),
            algorithms=[ALGORITHM],
            issuer=ISSUER,
            options={"require": ["exp", "iat", "sub", "iss", "tv"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError("Token inválido o vencido") from exc

    if payload.get("purpose") != ACCESS_PURPOSE:
        raise TokenError("El token no es de tipo access")
    if not str(payload["sub"]).isdigit():
        raise TokenError("Sujeto del token inválido")
    tv = payload["tv"]
    if isinstance(tv, bool) or not isinstance(tv, int):
        raise TokenError("Versión del token inválida")
    return payload

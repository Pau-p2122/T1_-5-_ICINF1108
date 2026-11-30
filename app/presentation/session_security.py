import os
import secrets

from fastapi import Header, Request, Response

from app.domain.exceptions.auth_exceptions import PermissionDeniedError
from app.security.refresh_tokens import REFRESH_TOKEN_DAYS, generate_csrf_token

REFRESH_COOKIE = "refresh_token"
CSRF_COOKIE = "csrf_token"
REFRESH_COOKIE_PATH = "/api/v1/auth"

# En producción (HTTPS) pon COOKIE_SECURE=true en el .env
COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"


def set_session_cookies(response: Response, refresh_token: str) -> str:
    max_age = REFRESH_TOKEN_DAYS * 24 * 3600
    csrf = generate_csrf_token()
    response.set_cookie(
        REFRESH_COOKIE,
        refresh_token,
        max_age=max_age,
        httponly=True,
        secure=COOKIE_SECURE,
        samesite="strict",
        path=REFRESH_COOKIE_PATH,
    )
    response.set_cookie(
        CSRF_COOKIE,
        csrf,
        max_age=max_age,
        httponly=False,
        secure=COOKIE_SECURE,
        samesite="strict",
        path="/",
    )
    response.headers["X-CSRF-Token"] = csrf
    return csrf


def clear_session_cookies(response: Response) -> None:
    response.delete_cookie(REFRESH_COOKIE, path=REFRESH_COOKIE_PATH)
    response.delete_cookie(CSRF_COOKIE, path="/")


def verify_csrf(request: Request, x_csrf_token: str | None = Header(default=None)):
    """Doble envío: el header debe coincidir con la cookie csrf_token."""
    cookie_token = request.cookies.get(CSRF_COOKIE)
    if (
        not cookie_token
        or not x_csrf_token
        or not secrets.compare_digest(cookie_token, x_csrf_token)
    ):
        raise PermissionDeniedError("Token CSRF inválido o ausente.", "CSRF_FAILED")

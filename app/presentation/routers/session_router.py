from fastapi import APIRouter, Depends, Request, Response, status
from sqlalchemy.orm import Session

from app.application.services.credentials_service import CredentialsService
from app.application.services.session_service import SessionService
from app.infrastructure.database import get_db
from app.presentation.dependencies import get_current_user
from app.presentation.schemas.auth_schemas import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.presentation.session_security import (
    REFRESH_COOKIE,
    clear_session_cookies,
    set_session_cookies,
    verify_csrf,
)
from app.security.tokens import ACCESS_TOKEN_MINUTES, create_access_token

router = APIRouter()


def _token_response(user) -> TokenResponse:
    return TokenResponse(
        access_token=create_access_token(user.id, user.role, user.token_version),
        expires_in=ACCESS_TOKEN_MINUTES * 60,
    )


@router.post(
    "/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """Registra un usuario nuevo con rol collector."""
    return CredentialsService(db).register(payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, response: Response, db: Session = Depends(get_db)):
    """Inicia sesión: devuelve el access token y deja el refresh en una cookie."""
    user = CredentialsService(db).authenticate(payload)
    refresh = SessionService(db).start(user)
    set_session_cookies(response, refresh)
    return _token_response(user)


@router.post(
    "/refresh", response_model=TokenResponse, dependencies=[Depends(verify_csrf)]
)
def refresh(request: Request, response: Response, db: Session = Depends(get_db)):
    """Rota el refresh token y entrega un access token nuevo."""
    user, new_refresh = SessionService(db).rotate(request.cookies.get(REFRESH_COOKIE))
    set_session_cookies(response, new_refresh)
    return _token_response(user)


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_csrf)],
)
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    """Cierra la sesión actual (revoca su refresh token)."""
    SessionService(db).logout(request.cookies.get(REFRESH_COOKIE))
    clear_session_cookies(response)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
def logout_all(
    response: Response,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cierra todas las sesiones del usuario autenticado."""
    SessionService(db).logout_all(current_user.id)
    clear_session_cookies(response)


@router.get("/me", response_model=UserResponse)
def me(current_user=Depends(get_current_user)):
    """Devuelve el usuario autenticado."""
    return current_user

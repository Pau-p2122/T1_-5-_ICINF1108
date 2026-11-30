from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.application.services.auth_service import AuthService
from app.infrastructure.database import get_db
from app.presentation.schemas.auth_schemas import (
    ForgotPasswordRequest,
    MessageResponse,
    ResetPasswordRequest,
)

router = APIRouter()
_shared_rate_limit_store: dict = {}

AUTH_ERROR_RESPONSES = {
    400: {
        "description": "Error de regla de negocio o token inválido/vencido/reutilizado",
        "content": {
            "application/json": {
                "example": {
                    "error": {
                        "code": "BUSINESS_ERROR",
                        "message": "Token de recuperación inválido o vencido.",
                        "details": [],
                    }
                }
            }
        },
    },
    422: {
        "description": "Error de validación de datos",
        "content": {
            "application/json": {
                "example": {
                    "error": {
                        "code": "VALIDATION_ERROR",
                        "message": "Los datos enviados no cumplen con el esquema o validaciones requeridas",
                        "details": [],
                    }
                }
            }
        },
    },
}


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(db=db, request_history=_shared_rate_limit_store)


@router.get("/", summary="Estado del módulo de autenticación")
def auth_status():
    return {"message": "Módulo de autenticación y usuarios activo"}


@router.post(
    "/forgot-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Solicitar recuperación de contraseña",
    description="Retorna un mensaje genérico para evitar enumeración de correos y aplica límite de solicitudes.",
    responses={422: AUTH_ERROR_RESPONSES[422]},
)
def forgot_password(
    payload: ForgotPasswordRequest,
    service: AuthService = Depends(get_auth_service),
):
    result = service.request_password_reset(payload.email)
    return MessageResponse(message=result["message"])


@router.post(
    "/reset-password",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
    summary="Restablecer contraseña con token",
    description="Valida un token de recuperación de uso único, actualiza la contraseña e invalida tokens/sesiones previas.",
    responses={400: AUTH_ERROR_RESPONSES[400], 422: AUTH_ERROR_RESPONSES[422]},
)
def reset_password(
    payload: ResetPasswordRequest,
    service: AuthService = Depends(get_auth_service),
):
    result = service.reset_password(
        token=payload.token,
        new_password=payload.new_password,
    )
    return MessageResponse(message=result["message"])

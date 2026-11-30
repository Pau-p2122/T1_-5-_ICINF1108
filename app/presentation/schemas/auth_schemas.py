import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---- Registro, login y sesión ----
class RegisterRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "coleccionista@test.com",
                "password": "ClaveSegura123!",
            }
        }
    )

    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "coleccionista@test.com",
                "password": "ClaveSegura123!",
            }
        }
    )

    email: EmailStr
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "id": 1,
                "email": "coleccionista@test.com",
                "role": "collector",
                "balance": 100.0,
            }
        },
    )

    id: int
    email: str
    role: str
    balance: float


class TokenResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "access_token": "eyJhbGciOiJIUzI1NiIs...",
                "token_type": "bearer",
                "expires_in": 900,
            }
        }
    )

    access_token: str
    token_type: str = "bearer"
    expires_in: int


# ---- Recuperación de contraseña ----
class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "email": "coleccionista@test.com",
            }
        }
    )

    email: EmailStr


class MessageResponse(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Si el correo está registrado, recibirás instrucciones para restablecer tu contraseña.",
            }
        }
    )

    message: str


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "token": "eyJhbGciOiJIUzI1NiIs...",
                "new_password": "NuevaClaveSegura123!",
            }
        }
    )

    token: str = Field(..., min_length=10)
    new_password: str = Field(..., min_length=12, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_password_strength(cls, value: str) -> str:
        if not re.search(r"[A-Z]", value):
            raise ValueError("La contraseña debe incluir al menos una letra mayúscula.")
        if not re.search(r"[a-z]", value):
            raise ValueError("La contraseña debe incluir al menos una letra minúscula.")
        if not re.search(r"\d", value):
            raise ValueError("La contraseña debe incluir al menos un número.")
        return value

from app.domain.exceptions.business_exceptions import BusinessException


class AuthenticationError(BusinessException):
    """401: no hay credenciales o son inválidas."""

    def __init__(
        self,
        message: str = "Debes iniciar sesión para acceder a este recurso.",
        error_code: str = "UNAUTHENTICATED",
    ):
        super().__init__(message=message, status_code=401, error_code=error_code)


class PermissionDeniedError(BusinessException):
    """403: hay sesión, pero no tienes permiso."""

    def __init__(
        self,
        message: str = "No tienes permisos para realizar esta acción.",
        error_code: str = "FORBIDDEN",
    ):
        super().__init__(message=message, status_code=403, error_code=error_code)

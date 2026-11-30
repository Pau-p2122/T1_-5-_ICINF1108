from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.domain.exceptions.business_exceptions import BusinessException
from app.infrastructure.repositories.user_repository import UserRepository
from app.presentation.schemas.auth_schemas import LoginRequest, RegisterRequest
from app.security.passwords import hash_password, needs_rehash, verify_password

MAX_FAILED_ATTEMPTS = 5
LOCK_MINUTES = 15

# Sirve para que tarde parecido cuando el correo no existe
_DUMMY_HASH = hash_password("clave-falsa-para-igualar-tiempos")


def _as_utc(value: datetime) -> datetime:
    # SQLite devuelve las fechas sin zona horaria
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


def _invalid_credentials() -> BusinessException:
    return BusinessException(
        "Correo o contraseña incorrectos.", 401, "INVALID_CREDENTIALS"
    )


class CredentialsService:
    def __init__(self, db: Session):
        self.users = UserRepository(db)

    def register(self, data: RegisterRequest):
        if self.users.get_by_email(data.email):
            raise BusinessException(
                "Ese correo ya está registrado.", 409, "EMAIL_ALREADY_REGISTERED"
            )
        # El rol siempre es collector: nadie puede registrarse como admin
        return self.users.create(
            email=data.email,
            password_hash=hash_password(data.password),
            role="collector",
        )

    def authenticate(self, data: LoginRequest):
        """Valida correo y clave. Devuelve el usuario o lanza 401 / 429."""
        user = self.users.get_by_email(data.email)
        if user is None:
            verify_password(data.password, _DUMMY_HASH)
            raise _invalid_credentials()

        now = datetime.now(timezone.utc)
        if user.locked_until is not None:
            if _as_utc(user.locked_until) > now:
                raise BusinessException(
                    "Cuenta bloqueada temporalmente por demasiados intentos fallidos.",
                    429,
                    "ACCOUNT_LOCKED",
                )
            self.users.reset_login_attempts(user)

        if not verify_password(data.password, user.password_hash):
            self.users.register_failed_login(
                user, MAX_FAILED_ATTEMPTS, now + timedelta(minutes=LOCK_MINUTES)
            )
            raise _invalid_credentials()

        if user.failed_login_attempts:
            self.users.reset_login_attempts(user)

        # Si la clave estaba en un formato viejo (por ejemplo, tras recuperar
        # la contraseña), se convierte a Argon2id al iniciar sesión.
        if needs_rehash(user.password_hash):
            self.users.update_password_hash(user, hash_password(data.password))

        return user

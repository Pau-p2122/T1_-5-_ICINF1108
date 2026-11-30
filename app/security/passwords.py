import hashlib
import hmac

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

# PasswordHasher usa Argon2id por defecto
_hasher = PasswordHasher()

MIN_PASSWORD_LENGTH = 12

# Formato que guarda el flujo de recuperación de contraseña
_LEGACY_PREFIX = "pbkdf2_sha256$"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def _verify_legacy_pbkdf2(password: str, stored_hash: str) -> bool:
    try:
        _, iter_str, salt, expected_hex = stored_hash.split("$", 3)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iter_str),
        )
        return hmac.compare_digest(digest.hex(), expected_hex)
    except Exception:
        return False


def verify_password(password: str, password_hash: str) -> bool:
    if password_hash.startswith(_LEGACY_PREFIX):
        return _verify_legacy_pbkdf2(password, password_hash)
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    if password_hash.startswith(_LEGACY_PREFIX):
        return True
    try:
        return _hasher.check_needs_rehash(password_hash)
    except InvalidHashError:
        return False

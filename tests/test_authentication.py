from datetime import datetime, timedelta, timezone

import jwt
import pytest

from app.application.services.session_service import SessionService
from app.domain.exceptions.auth_exceptions import AuthenticationError
from app.infrastructure.models.orm_models import UserModel
from app.security import tokens

EMAIL = "coleccionista@test.com"
PASSWORD = "una-clave-larga-123"

CARD = {
    "name": "Snorlax",
    "expansion": "Jungle",
    "rarity": "Rare",
    "card_number": "11/64",
}


# ---------------------------------------------------------------- helpers
def _register(client, email=EMAIL, password=PASSWORD):
    return client.post(
        "/api/v1/auth/register", json={"email": email, "password": password}
    )


def _login(client, email=EMAIL, password=PASSWORD):
    return client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )


def _register_and_login(client):
    assert _register(client).status_code == 201
    res = _login(client)
    assert res.status_code == 200
    return res


def _forge_token(key=None, algorithm=None, **overrides):
    """Arma un access token a mano para probar tokens inválidos."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": "1",
        "role": "collector",
        "purpose": tokens.ACCESS_PURPOSE,
        "iss": tokens.ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "jti": "test",
    }
    payload.update(overrides)
    return jwt.encode(
        payload,
        key if key is not None else tokens.SECRET_KEY,
        algorithm=algorithm or tokens.ALGORITHM,
    )


def _bearer(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}


def _assert_error_format(res, status_code, code):
    assert res.status_code == status_code
    error = res.json()["error"]
    assert error["code"] == code
    assert "message" in error
    assert error["details"] == []


# ------------------------------------------------------------- registro
def test_register_ok_returns_collector_without_password(client):
    res = _register(client)
    assert res.status_code == 201
    body = res.json()
    assert body["email"] == EMAIL
    assert body["role"] == "collector"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_duplicate_email_returns_409(client):
    assert _register(client).status_code == 201
    _assert_error_format(_register(client), 409, "EMAIL_ALREADY_REGISTERED")


def test_register_duplicate_email_is_case_insensitive(client):
    assert _register(client, email="Mix@Test.com").status_code == 201
    assert _register(client, email="mix@test.com").status_code == 409


def test_register_short_password_returns_422(client):
    res = _register(client, password="corta123")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "VALIDATION_ERROR"


def test_register_password_of_exactly_12_chars_is_accepted(client):
    assert _register(client, password="a" * 12).status_code == 201


def test_register_cannot_choose_admin_role(client):
    res = client.post(
        "/api/v1/auth/register",
        json={"email": EMAIL, "password": PASSWORD, "role": "admin"},
    )
    assert res.status_code == 201
    assert res.json()["role"] == "collector"


# ---------------------------------------------------------------- login
def test_login_returns_access_token_and_sets_cookies(client):
    res = _register_and_login(client)
    body = res.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["expires_in"] > 0
    assert "x-csrf-token" in res.headers
    set_cookie = res.headers.get("set-cookie", "").lower()
    assert "refresh_token=" in set_cookie
    assert "httponly" in set_cookie


def test_login_wrong_password_returns_401(client):
    _register(client)
    _assert_error_format(
        _login(client, password="clave-equivocada-123"), 401, "INVALID_CREDENTIALS"
    )


def test_login_unknown_email_returns_same_error_as_wrong_password(client):
    _register(client)
    unknown = _login(client, email="nadie@test.com")
    wrong = _login(client, password="clave-equivocada-123")
    assert unknown.status_code == wrong.status_code == 401
    assert unknown.json() == wrong.json()


def test_account_locks_after_five_failed_attempts(client):
    _register(client)
    for _ in range(5):
        assert _login(client, password="clave-equivocada-123").status_code == 401
    # Incluso con la clave correcta queda bloqueada
    _assert_error_format(_login(client), 429, "ACCOUNT_LOCKED")


def test_successful_login_resets_failed_attempts(client, db_session):
    _register(client)
    for _ in range(3):
        _login(client, password="clave-equivocada-123")
    assert _login(client).status_code == 200
    user = db_session.query(UserModel).filter_by(email=EMAIL).first()
    db_session.refresh(user)
    assert user.failed_login_attempts == 0


def test_login_migrates_legacy_pbkdf2_hash_to_argon2(client, db_session, sample_user):
    # sample_user guarda su clave con el hash pbkdf2 del flujo de recuperación
    assert not sample_user.password_hash.startswith("$argon2")
    res = _login(client, email=sample_user.email, password="OldPass123")
    assert res.status_code == 200
    db_session.refresh(sample_user)
    assert sample_user.password_hash.startswith("$argon2id$")


# --------------------------------------------------------- access token
def test_me_without_token_returns_401(client):
    res = client.get("/api/v1/auth/me")
    _assert_error_format(res, 401, "UNAUTHENTICATED")
    assert res.headers.get("www-authenticate") == "Bearer"


def test_me_with_valid_token_returns_user(client):
    token = _register_and_login(client).json()["access_token"]
    res = client.get("/api/v1/auth/me", headers=_bearer(token))
    assert res.status_code == 200
    assert res.json()["email"] == EMAIL


def test_me_with_garbage_token_returns_401(client):
    _assert_error_format(
        client.get("/api/v1/auth/me", headers=_bearer("abc")), 401, "INVALID_TOKEN"
    )


def test_me_with_expired_token_returns_401(client, sample_user):
    expired = _forge_token(
        sub=str(sample_user.id),
        iat=datetime.now(timezone.utc) - timedelta(hours=2),
        exp=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    _assert_error_format(
        client.get("/api/v1/auth/me", headers=_bearer(expired)), 401, "INVALID_TOKEN"
    )


def test_me_with_wrong_signature_returns_401(client, sample_user):
    forged = _forge_token(
        key="otra-clave-distinta-de-64-caracteres-" * 2, sub=str(sample_user.id)
    )
    _assert_error_format(
        client.get("/api/v1/auth/me", headers=_bearer(forged)), 401, "INVALID_TOKEN"
    )


def test_me_with_alg_none_token_returns_401(client, sample_user):
    unsigned = jwt.encode(
        {
            "sub": str(sample_user.id),
            "purpose": tokens.ACCESS_PURPOSE,
            "iss": tokens.ISSUER,
            "iat": datetime.now(timezone.utc),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        key=None,
        algorithm="none",
    )
    _assert_error_format(
        client.get("/api/v1/auth/me", headers=_bearer(unsigned)), 401, "INVALID_TOKEN"
    )


def test_me_with_wrong_purpose_returns_401(client, sample_user):
    wrong = _forge_token(sub=str(sample_user.id), purpose="password_reset")
    _assert_error_format(
        client.get("/api/v1/auth/me", headers=_bearer(wrong)), 401, "INVALID_TOKEN"
    )


def test_me_with_wrong_issuer_returns_401(client, sample_user):
    wrong = _forge_token(sub=str(sample_user.id), iss="otro-sistema")
    assert client.get("/api/v1/auth/me", headers=_bearer(wrong)).status_code == 401


def test_me_with_token_of_deleted_user_returns_401(client):
    ghost = _forge_token(sub="99999")
    _assert_error_format(
        client.get("/api/v1/auth/me", headers=_bearer(ghost)), 401, "INVALID_TOKEN"
    )


# -------------------------------------------------- refresh y logout (HTTP)
def test_refresh_with_csrf_returns_new_access_token(client):
    login = _register_and_login(client)
    res = client.post(
        "/api/v1/auth/refresh", headers={"X-CSRF-Token": login.headers["x-csrf-token"]}
    )
    assert res.status_code == 200
    assert res.json()["access_token"]
    # El CSRF cambia en cada refresh
    assert res.headers["x-csrf-token"] != login.headers["x-csrf-token"]


def test_refresh_without_csrf_header_returns_403(client):
    _register_and_login(client)
    _assert_error_format(client.post("/api/v1/auth/refresh"), 403, "CSRF_FAILED")


def test_refresh_with_stale_csrf_returns_403(client):
    login = _register_and_login(client)
    old_csrf = login.headers["x-csrf-token"]
    assert (
        client.post(
            "/api/v1/auth/refresh", headers={"X-CSRF-Token": old_csrf}
        ).status_code
        == 200
    )
    _assert_error_format(
        client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": old_csrf}),
        403,
        "CSRF_FAILED",
    )


def test_refresh_without_login_returns_403(client):
    # Sin sesión tampoco hay cookie de CSRF
    assert client.post("/api/v1/auth/refresh").status_code == 403


def test_logout_returns_204_and_requires_csrf(client):
    login = _register_and_login(client)
    assert client.post("/api/v1/auth/logout").status_code == 403
    res = client.post(
        "/api/v1/auth/logout", headers={"X-CSRF-Token": login.headers["x-csrf-token"]}
    )
    assert res.status_code == 204


def test_logout_all_requires_authentication(client):
    _assert_error_format(client.post("/api/v1/auth/logout-all"), 401, "UNAUTHENTICATED")


def test_logout_all_returns_204(client):
    token = _register_and_login(client).json()["access_token"]
    res = client.post("/api/v1/auth/logout-all", headers=_bearer(token))
    assert res.status_code == 204


# ------------------------------------- refresh: rotación y reutilización
def test_refresh_token_is_stored_hashed(db_session, sample_user):
    from app.infrastructure.models.orm_models import RefreshTokenModel

    plain = SessionService(db_session).start(sample_user)
    stored = db_session.query(RefreshTokenModel).one()
    assert stored.token_hash != plain
    assert plain not in stored.token_hash


def test_rotation_issues_a_new_token(db_session, sample_user):
    service = SessionService(db_session)
    plain = service.start(sample_user)
    user, new_plain = service.rotate(plain)
    assert user.id == sample_user.id
    assert new_plain != plain


def test_reusing_a_rotated_token_revokes_the_whole_session(db_session, sample_user):
    service = SessionService(db_session)
    first = service.start(sample_user)
    _, second = service.rotate(first)

    with pytest.raises(AuthenticationError) as reuse:
        service.rotate(first)
    assert reuse.value.error_code == "REFRESH_TOKEN_REUSED"

    # El token nuevo de esa misma sesión también quedó revocado
    with pytest.raises(AuthenticationError) as after:
        service.rotate(second)
    assert after.value.error_code == "REFRESH_TOKEN_REUSED"


def test_reuse_does_not_affect_other_sessions(db_session, sample_user):
    service = SessionService(db_session)
    session_a = service.start(sample_user)
    session_b = service.start(sample_user)
    service.rotate(session_a)
    with pytest.raises(AuthenticationError):
        service.rotate(session_a)
    # La otra sesión del mismo usuario sigue viva
    _, new_b = service.rotate(session_b)
    assert new_b


def test_logout_revokes_refresh_token(db_session, sample_user):
    service = SessionService(db_session)
    plain = service.start(sample_user)
    service.logout(plain)
    with pytest.raises(AuthenticationError) as exc:
        service.rotate(plain)
    assert exc.value.error_code == "REFRESH_TOKEN_REUSED"


def test_logout_all_revokes_every_session(db_session, sample_user):
    service = SessionService(db_session)
    a = service.start(sample_user)
    b = service.start(sample_user)
    service.logout_all(sample_user.id)
    for plain in (a, b):
        with pytest.raises(AuthenticationError):
            service.rotate(plain)


def test_unknown_refresh_token_is_rejected(db_session):
    with pytest.raises(AuthenticationError) as exc:
        SessionService(db_session).rotate("token-que-no-existe")
    assert exc.value.error_code == "INVALID_REFRESH_TOKEN"


def test_missing_refresh_token_is_rejected(db_session):
    with pytest.raises(AuthenticationError) as exc:
        SessionService(db_session).rotate(None)
    assert exc.value.error_code == "MISSING_REFRESH_TOKEN"


def test_expired_refresh_token_is_rejected(db_session, sample_user):
    from app.infrastructure.models.orm_models import RefreshTokenModel

    service = SessionService(db_session)
    plain = service.start(sample_user)
    stored = db_session.query(RefreshTokenModel).one()
    stored.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()
    with pytest.raises(AuthenticationError) as exc:
        service.rotate(plain)
    assert exc.value.error_code == "EXPIRED_REFRESH_TOKEN"


# ------------------------------------------------------------- permisos
def test_create_card_without_token_returns_401(client):
    _assert_error_format(
        client.post("/api/v1/cards/", json=CARD), 401, "UNAUTHENTICATED"
    )


def test_create_card_as_collector_returns_403(client, user_headers):
    res = client.post("/api/v1/cards/", json=CARD, headers=user_headers)
    _assert_error_format(res, 403, "FORBIDDEN")


def test_create_card_as_admin_returns_201(client, admin_headers):
    assert (
        client.post("/api/v1/cards/", json=CARD, headers=admin_headers).status_code
        == 201
    )


def test_update_and_delete_card_as_collector_return_403(
    client, admin_headers, user_headers
):
    card_id = client.post("/api/v1/cards/", json=CARD, headers=admin_headers).json()[
        "id"
    ]
    assert (
        client.put(
            f"/api/v1/cards/{card_id}", json={"rarity": "Common"}, headers=user_headers
        ).status_code
        == 403
    )
    assert (
        client.delete(f"/api/v1/cards/{card_id}", headers=user_headers).status_code
        == 403
    )


def test_update_and_delete_card_without_token_return_401(client):
    assert client.put("/api/v1/cards/1", json={"rarity": "Common"}).status_code == 401
    assert client.delete("/api/v1/cards/1").status_code == 401


def test_list_cards_is_public(client):
    assert client.get("/api/v1/cards/").status_code == 200


def test_role_is_read_from_database_not_from_token(
    client, db_session, admin_user, admin_headers
):
    assert (
        client.post("/api/v1/cards/", json=CARD, headers=admin_headers).status_code
        == 201
    )
    # Le quitan el rol de admin, pero su token sigue vigente
    admin_user.role = "collector"
    db_session.commit()
    assert (
        client.post("/api/v1/cards/", json=CARD, headers=admin_headers).status_code
        == 403
    )


def test_inventory_without_token_returns_401(client, sample_user):
    assert client.get(f"/api/v1/inventory/{sample_user.id}").status_code == 401
    assert client.get("/api/v1/inventory/me").status_code == 401
    assert client.post("/api/v1/inventory/", json={"card_id": 1}).status_code == 401


def test_user_can_read_own_inventory(client, sample_user, user_headers):
    assert client.get("/api/v1/inventory/me", headers=user_headers).status_code == 200
    assert (
        client.get(
            f"/api/v1/inventory/{sample_user.id}", headers=user_headers
        ).status_code
        == 200
    )


def test_user_cannot_read_another_users_inventory(client, second_user, user_headers):
    res = client.get(f"/api/v1/inventory/{second_user.id}", headers=user_headers)
    _assert_error_format(res, 403, "FORBIDDEN")


def test_admin_can_read_any_inventory(client, sample_user, admin_headers):
    res = client.get(f"/api/v1/inventory/{sample_user.id}", headers=admin_headers)
    assert res.status_code == 200


def test_trades_without_token_return_401(client):
    assert client.post("/api/v1/trades/", json={}).status_code == 401
    assert client.post("/api/v1/trades/1/accept").status_code == 401


def test_user_id_in_query_string_is_not_used_as_identity(client):
    # Antes el usuario viajaba como ?current_user_id=1; ahora se ignora
    assert client.post("/api/v1/trades/1/accept?current_user_id=1").status_code == 401
    assert (
        client.post(
            "/api/v1/inventory/?current_user_id=1", json={"card_id": 1}
        ).status_code
        == 401
    )

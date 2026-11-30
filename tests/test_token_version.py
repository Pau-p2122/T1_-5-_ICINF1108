from datetime import datetime, timedelta, timezone

import jwt

from app.application.services.auth_service import AuthService
from app.security import tokens

EMAIL = "sesiones@test.com"
PASSWORD = "una-clave-larga-123"
NEW_PASSWORD = "ValidNewPass123"


def _forge(sub, **overrides):
    """Arma un access token a mano. Un override en None quita ese claim."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(sub),
        "role": "collector",
        "tv": 1,
        "purpose": tokens.ACCESS_PURPOSE,
        "iss": tokens.ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=5),
        "jti": "test",
    }
    payload.update(overrides)
    payload = {k: v for k, v in payload.items() if v is not None}
    return jwt.encode(payload, tokens.SECRET_KEY, algorithm=tokens.ALGORITHM)


def _bearer(token):
    return {"Authorization": f"Bearer {token}"}


def _reset_password(db_session, email, new_password=NEW_PASSWORD):
    service = AuthService(db=db_session)
    reset_token = service.request_password_reset(email)["reset_token"]
    service.reset_password(reset_token, new_password)


def test_access_token_carries_token_version():
    token = tokens.create_access_token(5, "collector", 3)
    assert tokens.decode_access_token(token)["tv"] == 3


def test_token_with_current_version_is_accepted(client, sample_user, user_headers):
    assert client.get("/api/v1/auth/me", headers=user_headers).status_code == 200


def test_token_with_stale_version_is_rejected(
    client, db_session, sample_user, user_headers
):
    assert client.get("/api/v1/auth/me", headers=user_headers).status_code == 200
    sample_user.token_version += 1
    db_session.commit()

    res = client.get("/api/v1/auth/me", headers=user_headers)
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "TOKEN_REVOKED"


def test_token_issued_after_the_bump_is_accepted(client, db_session, sample_user):
    sample_user.token_version += 1
    db_session.commit()
    fresh = tokens.create_access_token(
        sample_user.id, sample_user.role, sample_user.token_version
    )
    assert client.get("/api/v1/auth/me", headers=_bearer(fresh)).status_code == 200


def test_token_without_version_is_rejected(client, sample_user):
    token = _forge(sample_user.id, tv=None)
    res = client.get("/api/v1/auth/me", headers=_bearer(token))
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "INVALID_TOKEN"


def test_token_with_non_integer_version_is_rejected(client, sample_user):
    token = _forge(sample_user.id, tv="1")
    res = client.get("/api/v1/auth/me", headers=_bearer(token))
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "INVALID_TOKEN"


def test_password_reset_invalidates_existing_access_tokens(
    client, db_session, sample_user, user_headers
):
    assert client.get("/api/v1/auth/me", headers=user_headers).status_code == 200
    _reset_password(db_session, sample_user.email)

    res = client.get("/api/v1/auth/me", headers=user_headers)
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "TOKEN_REVOKED"


def test_password_reset_revokes_refresh_tokens(client, db_session):
    assert (
        client.post(
            "/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD}
        ).status_code
        == 201
    )
    login = client.post(
        "/api/v1/auth/login", json={"email": EMAIL, "password": PASSWORD}
    )
    assert login.status_code == 200
    csrf = login.headers["x-csrf-token"]

    _reset_password(db_session, EMAIL)

    # El refresh de la sesión anterior ya no sirve
    res = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"


def test_login_with_new_password_works_after_reset(client, db_session):
    client.post("/api/v1/auth/register", json={"email": EMAIL, "password": PASSWORD})
    _reset_password(db_session, EMAIL)

    res = client.post(
        "/api/v1/auth/login", json={"email": EMAIL, "password": NEW_PASSWORD}
    )
    assert res.status_code == 200
    me = client.get("/api/v1/auth/me", headers=_bearer(res.json()["access_token"]))
    assert me.status_code == 200

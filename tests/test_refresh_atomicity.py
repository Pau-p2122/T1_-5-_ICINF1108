from datetime import datetime, timedelta, timezone

import pytest

from app.application.services.session_service import SessionService
from app.domain.exceptions.auth_exceptions import AuthenticationError
from app.infrastructure.models.orm_models import RefreshTokenModel
from app.infrastructure.repositories.refresh_token_repository import (
    RefreshTokenRepository,
)
from app.security.refresh_tokens import hash_refresh_token


def _count(db_session) -> int:
    return db_session.query(RefreshTokenModel).count()


def test_claim_succeeds_only_once(db_session, sample_user):
    plain = SessionService(db_session).start(sample_user)
    repo = RefreshTokenRepository(db_session)
    stored = repo.get_by_hash(hash_refresh_token(plain))
    now = datetime.now(timezone.utc)

    assert repo.claim_for_rotation(stored.id, now) is True
    db_session.commit()
    # Un segundo intento sobre el mismo token pierde la carrera
    assert repo.claim_for_rotation(stored.id, now) is False


def test_claim_fails_on_revoked_token(db_session, sample_user):
    service = SessionService(db_session)
    plain = service.start(sample_user)
    repo = RefreshTokenRepository(db_session)
    stored = repo.get_by_hash(hash_refresh_token(plain))
    repo.revoke_family(stored.family_id, datetime.now(timezone.utc))

    assert repo.claim_for_rotation(stored.id, datetime.now(timezone.utc)) is False


def test_rotation_creates_exactly_one_new_token(db_session, sample_user):
    service = SessionService(db_session)
    plain = service.start(sample_user)
    assert _count(db_session) == 1
    service.rotate(plain)
    assert _count(db_session) == 2


def test_rotation_that_loses_the_race_is_treated_as_reuse(
    db_session, sample_user, monkeypatch
):
    service = SessionService(db_session)
    plain = service.start(sample_user)
    stored = RefreshTokenRepository(db_session).get_by_hash(hash_refresh_token(plain))

    # Simula que otra petición ya se llevó el token entre la lectura y el UPDATE
    monkeypatch.setattr(
        RefreshTokenRepository, "claim_for_rotation", lambda self, token_id, when: False
    )

    with pytest.raises(AuthenticationError) as exc:
        service.rotate(plain)
    assert exc.value.error_code == "REFRESH_TOKEN_REUSED"

    # No se emitió ningún token nuevo y la familia quedó revocada
    assert _count(db_session) == 1
    db_session.refresh(stored)
    assert stored.revoked_at is not None


def test_failed_rotation_leaves_no_orphan_token(db_session, sample_user):
    service = SessionService(db_session)
    plain = service.start(sample_user)
    stored = db_session.query(RefreshTokenModel).one()
    stored.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    with pytest.raises(AuthenticationError):
        service.rotate(plain)
    assert _count(db_session) == 1
    db_session.refresh(stored)
    assert stored.used_at is None


def test_refresh_over_http_rotates_and_old_token_is_rejected(client):
    client.post(
        "/api/v1/auth/register",
        json={"email": "atomico@test.com", "password": "una-clave-larga-123"},
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "atomico@test.com", "password": "una-clave-larga-123"},
    )
    old_refresh = client.cookies.get("refresh_token")
    csrf = login.headers["x-csrf-token"]

    first = client.post("/api/v1/auth/refresh", headers={"X-CSRF-Token": csrf})
    assert first.status_code == 200

    # El cliente intenta reutilizar el refresh anterior
    client.cookies.set("refresh_token", old_refresh, path="/api/v1/auth")
    replay = client.post(
        "/api/v1/auth/refresh",
        headers={"X-CSRF-Token": first.headers["x-csrf-token"]},
    )
    assert replay.status_code == 401
    assert replay.json()["error"]["code"] == "REFRESH_TOKEN_REUSED"

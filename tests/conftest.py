import hashlib
import os
import subprocess
import sys

os.environ.setdefault("SECRET_KEY", "clave-solo-para-pruebas-no-usar-en-produccion")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.infrastructure.database import Base, get_db
from app.infrastructure.models.orm_models import UserModel
from app.main import create_app
from app.presentation.routers import auth_router
from app.security.passwords import hash_password
from app.security.tokens import create_access_token


def _legacy_pbkdf2_hash(
    password: str, salt: str = "testsalt1234", iterations: int = 100_000
) -> str:
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt.encode("utf-8"), iterations
    )
    return f"pbkdf2_sha256${iterations}${salt}${digest.hex()}"


@pytest.fixture(scope="session")
def migrated_database_url(tmp_path_factory):
    db_url = os.getenv("TEST_DATABASE_URL")
    if not db_url and os.getenv("RUN_MIGRATIONS") == "1":
        db_file = tmp_path_factory.mktemp("migrations") / "test_migrated.db"
        db_url = f"sqlite:///{db_file}"

    if not db_url:
        return None

    env = os.environ.copy()
    env["DATABASE_URL"] = db_url
    subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        check=True,
        env=env,
    )
    return db_url


@pytest.fixture()
def db_session(migrated_database_url):
    if migrated_database_url:
        engine = create_engine(migrated_database_url)
        TestingSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=engine
        )
        session = TestingSessionLocal()
        try:
            yield session
            session.rollback()
        finally:
            session.close()
            with engine.begin() as conn:
                for table in reversed(Base.metadata.sorted_tables):
                    conn.execute(table.delete())
            engine.dispose()
    else:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        TestingSessionLocal = sessionmaker(
            autocommit=False, autoflush=False, bind=engine
        )
        Base.metadata.create_all(bind=engine)
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()
            Base.metadata.drop_all(bind=engine)
            engine.dispose()


@pytest.fixture()
def client(db_session):
    auth_router._shared_rate_limit_store.clear()
    app = create_app()

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def sample_user(db_session):
    user = UserModel(
        email="trainer@tcg.cl",
        password_hash=_legacy_pbkdf2_hash("OldPass123"),
        balance=100.0,
        role="collector",
        token_version=1,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def second_user(db_session):
    user = UserModel(
        email="rival@tcg.cl",
        password_hash=hash_password("RivalPass123"),
        balance=50.0,
        role="collector",
        token_version=1,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


@pytest.fixture()
def admin_user(db_session):
    user = UserModel(
        email="admin@tcg.cl",
        password_hash=hash_password("AdminPass123"),
        balance=0.0,
        role="admin",
        token_version=1,
    )
    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)
    return user


def _bearer(user) -> dict:
    token = create_access_token(user.id, user.role, user.token_version)
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(admin_user):
    return _bearer(admin_user)


@pytest.fixture()
def user_headers(sample_user):
    return _bearer(sample_user)

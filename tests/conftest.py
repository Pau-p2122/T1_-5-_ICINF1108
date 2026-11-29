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


@pytest.fixture(scope="session")
def migrated_database_url(tmp_path_factory):
    """Aplica migraciones de Alembic si se solicita TEST_DATABASE_URL o RUN_MIGRATIONS=1."""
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
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        session = TestingSessionLocal()
        try:
            yield session
            session.rollback()
        finally:
            session.close()
    else:
        engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        Base.metadata.create_all(bind=engine)
        session = TestingSessionLocal()
        try:
            yield session
        finally:
            session.close()
            Base.metadata.drop_all(bind=engine)

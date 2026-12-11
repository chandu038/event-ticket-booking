import pytest
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from app.core.config import settings
from fastapi.testclient import TestClient

from app.main import app
from app.db.session import get_db
from pathlib import Path

from alembic import command
from alembic.config import Config

@pytest.fixture(scope="session")
def test_engine():
    if not settings.test_database_url:
        raise RuntimeError("TEST_DATABASE_URL is not configured")

    url = make_url(settings.test_database_url)

    if url.database != "event_booking_test":
        raise RuntimeError("Tests must use the test database")

    engine = create_engine(
        url,
        pool_pre_ping=True,
    )

    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db_session(test_engine):
    connection = test_engine.connect()
    transaction = connection.begin()

    session_factory = sessionmaker(
        bind=connection,
        autoflush=False,
        expire_on_commit=False,
        join_transaction_mode="create_savepoint",
    )

    session = session_factory()

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()

@pytest.fixture
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)
@pytest.fixture(scope="session")
def test_engine():
    if not settings.test_database_url:
        raise RuntimeError("TEST_DATABASE_URL is not configured")

    url = make_url(settings.test_database_url)

    if url.database != "event_booking_test":
        raise RuntimeError("Tests must use the test database")

    engine = create_engine(url, pool_pre_ping=True)

    try:
        backend_dir = Path(__file__).resolve().parents[1]

        alembic_config = Config(
            str(backend_dir / "alembic.ini")
        )

        alembic_config.set_main_option(
            "script_location",
            str(backend_dir / "alembic"),
        )

        with engine.begin() as connection:
            alembic_config.attributes["connection"] = connection

            command.upgrade(alembic_config, "head")

        yield engine

    finally:
        engine.dispose()
"""Shared pytest fixtures with an isolated in-memory SQLite database."""

from collections.abc import Generator

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create a fresh in-memory SQLite database for each test function."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_fk(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Return a FastAPI TestClient wired to the isolated test DB session."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_login(
    client: TestClient,
    username: str,
    email: str,
    full_name: str,
    password: str = "SecretPass123",
) -> tuple[dict, dict[str, str]]:
    """Helper to register a user and return (user_json, auth_headers)."""
    reg_resp = client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": email,
            "full_name": full_name,
            "password": password,
        },
    )
    assert reg_resp.status_code == 201, reg_resp.text
    login_resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert login_resp.status_code == 200, login_resp.text
    token = login_resp.json()["access_token"]
    return reg_resp.json(), {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_user(client: TestClient) -> tuple[dict, dict[str, str]]:
    """First registered user (automatically Admin)."""
    return register_and_login(client, "admin_alice", "alice@example.com", "Alice Admin")


@pytest.fixture()
def member_user(
    client: TestClient, admin_user: tuple[dict, dict[str, str]]
) -> tuple[dict, dict[str, str]]:
    """Second registered user (Member role)."""
    return register_and_login(client, "dev_bob", "bob@example.com", "Bob Member")


@pytest.fixture()
def second_member(
    client: TestClient, admin_user: tuple[dict, dict[str, str]]
) -> tuple[dict, dict[str, str]]:
    """Third registered user (Member role)."""
    return register_and_login(client, "qa_carol", "carol@example.com", "Carol QA")


@pytest.fixture()
def sample_project(
    client: TestClient, admin_user: tuple[dict, dict[str, str]]
) -> dict:
    """Create a default project for issue tests."""
    _, headers = admin_user
    resp = client.post(
        "/api/v1/projects",
        json={"key": "MIT", "name": "Mini Issue Tracker", "description": "Core project"},
        headers=headers,
    )
    assert resp.status_code == 201
    return resp.json()

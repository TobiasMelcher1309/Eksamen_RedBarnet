from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import hash_password, require_api_key
from app.database.base import Base
from app.database.connection import get_db
from app.main import app
from app.models.user import User


def make_test_database() -> tuple[object, sessionmaker[Session]]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine, sessionmaker(bind=engine, autoflush=False, autocommit=False)


def test_login_creates_session_and_me_returns_user(monkeypatch) -> None:
    engine, test_session = make_test_database()

    def override_get_db() -> Generator[Session, None, None]:
        with test_session() as db:
            yield db

    with test_session() as db:
        db.add(
            User(
                email="employee@example.com",
                full_name="Test Employee",
                password_hash=hash_password("a-secure-test-password"),
                role="employee",
            )
        )
        db.commit()

    monkeypatch.setattr(
        settings, "api_key", "test-signing-key-that-is-at-least-32-characters"
    )
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides.pop(require_api_key, None)
    try:
        client = TestClient(app)
        login = client.post(
            "/api/auth/login",
            json={
                "email": "employee@example.com",
                "password": "a-secure-test-password",
            },
        )
        assert login.status_code == 200
        assert login.json()["role"] == "employee"
        assert "rb_session" in client.cookies

        current_user = client.get("/api/auth/me")
        assert current_user.status_code == 200
        assert current_user.json()["email"] == "employee@example.com"

        logout = client.post("/api/auth/logout")
        assert logout.status_code == 200
        assert "rb_session" not in client.cookies
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_login_rejects_wrong_password() -> None:
    engine, test_session = make_test_database()

    def override_get_db() -> Generator[Session, None, None]:
        with test_session() as db:
            yield db

    with test_session() as db:
        db.add(
            User(
                email="employee@example.com",
                full_name="Test Employee",
                password_hash=hash_password("correct-password"),
                role="employee",
            )
        )
        db.commit()

    app.dependency_overrides[get_db] = override_get_db
    try:
        response = TestClient(app).post(
            "/api/auth/login",
            json={"email": "employee@example.com", "password": "wrong-password"},
        )
        assert response.status_code == 401
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

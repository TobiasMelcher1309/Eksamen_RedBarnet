from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.security import require_api_key
from app.database.base import Base
from app.database.connection import get_db
from app.main import app


def make_test_client() -> tuple[TestClient, object]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db() -> Generator[Session, None, None]:
        with test_session() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[require_api_key] = lambda: {"sub": 1, "role": "admin"}
    return TestClient(app), engine


def test_workflow_case_can_be_created_listed_and_closed() -> None:
    client, engine = make_test_client()
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "INSERT INTO donors (id, external_id, full_name, status) "
                "VALUES (1, 'TEST-1', 'Test Donor', 'active')"
            )
            connection.exec_driver_sql(
                "INSERT INTO churn_results (donor_id, score, risk_level) "
                "VALUES (1, 0.8, 'high')"
            )

        created = client.post("/api/workflow/cases", json={"donor_id": 1})
        assert created.status_code == 201
        case = created.json()
        assert case["donor_name"] == "Test Donor"
        assert case["status"] == "open"
        assert "Prioritér personlig kontakt" in case["recommendation"]

        listed = client.get("/api/workflow/cases")
        assert listed.status_code == 200
        assert len(listed.json()) == 1

        started = client.patch(
            f"/api/workflow/cases/{case['id']}",
            json={"status": "in_progress"},
        )
        assert started.status_code == 200
        assert started.json()["status"] == "in_progress"

        closed = client.patch(
            f"/api/workflow/cases/{case['id']}",
            json={"status": "closed"},
        )
        assert closed.status_code == 200
        assert closed.json()["status"] == "closed"
        assert closed.json()["closed_at"] is not None
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_workflow_rejects_inactive_donor_and_duplicate_open_case() -> None:
    client, engine = make_test_client()
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "INSERT INTO donors (id, external_id, full_name, status) "
                "VALUES (1, 'TEST-1', 'Active Donor', 'active'), "
                "(2, 'TEST-2', 'Inactive Donor', 'inactive')"
            )

        inactive = client.post("/api/workflow/cases", json={"donor_id": 2})
        assert inactive.status_code == 400

        first = client.post("/api/workflow/cases", json={"donor_id": 1})
        assert first.status_code == 201
        duplicate = client.post("/api/workflow/cases", json={"donor_id": 1})
        assert duplicate.status_code == 409
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_workflow_requires_authentication() -> None:
    client, engine = make_test_client()
    app.dependency_overrides.pop(require_api_key, None)
    try:
        response = client.get("/api/workflow/cases")
        assert response.status_code in {401, 503}
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

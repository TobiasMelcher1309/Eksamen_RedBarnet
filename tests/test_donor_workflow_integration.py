from collections.abc import Generator

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.security import hash_password
from app.database.base import Base
from app.database.connection import get_db
from app.main import app
from app.models import ChurnResult, Donor, WorkflowCase
from app.models.user import User


def test_employee_can_complete_donor_follow_up_workflow(monkeypatch) -> None:
    """Exercise login, donor retrieval, case creation and case closure together."""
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

    monkeypatch.setattr(
        settings, "api_key", "integration-test-signing-key-at-least-32-chars"
    )
    app.dependency_overrides[get_db] = override_get_db

    with test_session() as db:
        db.add(
            User(
                email="employee@example.com",
                full_name="Test Employee",
                password_hash=hash_password("integration-test-password"),
                role="employee",
                is_active=True,
            )
        )
        donor = Donor(
            external_id="INTEGRATION-1",
            full_name="Integration Test Donor",
            email="donor@example.com",
            status="active",
        )
        db.add(donor)
        db.flush()
        db.add(ChurnResult(donor_id=donor.id, score=0.82, risk_level="high"))
        db.commit()
        donor_id = donor.id

    try:
        client = TestClient(app)

        # 1. Employee logs in and receives the session cookie.
        login = client.post(
            "/api/auth/login",
            json={
                "email": "employee@example.com",
                "password": "integration-test-password",
            },
        )
        assert login.status_code == 200
        assert login.json()["role"] == "employee"
        assert "rb_session" in client.cookies

        # 2. The authenticated session can retrieve the donor overview.
        donors = client.get("/api/donors")
        assert donors.status_code == 200
        assert any(donor["id"] == donor_id for donor in donors.json())

        # 3. Employee creates a follow-up case for the active high-risk donor.
        created = client.post(
            "/api/workflow/cases",
            json={"donor_id": donor_id},
        )
        assert created.status_code == 201
        case_data = created.json()
        assert case_data["donor_name"] == "Integration Test Donor"
        assert case_data["status"] == "open"
        assert "Prioritér personlig kontakt" in case_data["recommendation"]

        # 4. The case is visible in the workflow overview.
        cases = client.get("/api/workflow/cases")
        assert cases.status_code == 200
        assert any(item["id"] == case_data["id"] for item in cases.json())

        # 5. Employee starts and then closes the case.
        started = client.patch(
            f"/api/workflow/cases/{case_data['id']}",
            json={"status": "in_progress"},
        )
        assert started.status_code == 200
        assert started.json()["status"] == "in_progress"

        closed = client.patch(
            f"/api/workflow/cases/{case_data['id']}",
            json={"status": "closed"},
        )
        assert closed.status_code == 200
        assert closed.json()["status"] == "closed"
        assert closed.json()["closed_at"] is not None

        # 6. The completed case remains stored in the database.
        with test_session() as db:
            stored_case = db.scalar(
                select(WorkflowCase).where(WorkflowCase.id == case_data["id"])
            )
            assert stored_case is not None
            assert stored_case.status == "closed"

        # 7. The employee can log out and the protected API is no longer available.
        logout = client.post("/api/auth/logout")
        assert logout.status_code == 200
        protected = client.get("/api/donors")
        assert protected.status_code == 401
    finally:
        app.dependency_overrides.clear()
        engine.dispose()

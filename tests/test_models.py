from app.database.base import Base

from app import models


def test_all_expected_tables_are_registered() -> None:
    expected = {
        "donors",
        "donations",
        "agreements",
        "interactions",
        "churn_results",
        "workflow_cases",
        "recommendations",
        "users",
    }

    assert expected.issubset(set(Base.metadata.tables))
    assert models.Donor.__tablename__ == "donors"

from app.main import app
from app.machine_learning.churn import _risk_level


def test_churn_routes_are_registered() -> None:
    paths = set(app.openapi()["paths"])
    assert "/api/churn/train" in paths
    assert "/api/churn/predictions" in paths


def test_risk_level_thresholds() -> None:
    assert _risk_level(0.20) == "low"
    assert _risk_level(0.50) == "medium"
    assert _risk_level(0.80) == "high"



def test_workflow_routes_are_registered() -> None:
    paths = set(app.openapi()["paths"])
    assert "/api/workflow/cases" in paths
    assert "/api/workflow/cases/{case_id}" in paths

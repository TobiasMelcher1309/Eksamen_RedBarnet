from app.main import app


def test_donor_routes_are_registered() -> None:
    paths = set(app.openapi()["paths"])
    assert "/api/donors" in paths
    assert "/api/donors/{donor_id}" in paths

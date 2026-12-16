from app.main import app


def test_donor_routes_are_registered() -> None:
    paths = app.openapi()["paths"]
    assert "/api/donors" in paths
    assert "/api/donors/{donor_id}" in paths
    assert "get" in paths["/api/donors"]
    assert "post" in paths["/api/donors"]

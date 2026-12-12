from app.main import app


def test_donor_routes_are_registered() -> None:
    paths = {route.path for route in app.routes}
    assert "/api/donors" in paths
    assert "/api/donors/{donor_id}" in paths

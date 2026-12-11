from fastapi.testclient import TestClient

from app.main import create_app


def test_unknown_route_uses_error_shape(client):
    res = client.get("/api/nope")

    assert res.status_code == 404
    assert res.json() == {"detail": "Not Found", "code": "NOT_FOUND"}


def test_wrong_method_uses_error_shape(client):
    res = client.delete("/api/health")

    assert res.status_code == 405
    assert res.json() == {"detail": "Method Not Allowed", "code": "METHOD_NOT_ALLOWED"}


def test_unhandled_error_hides_internals():
    app = create_app()

    @app.get("/api/boom")
    def boom():
        raise RuntimeError("secret stack detail")

    with TestClient(app, raise_server_exceptions=False) as c:
        res = c.get("/api/boom")

    assert res.status_code == 500
    assert res.json() == {"detail": "Internal server error", "code": "INTERNAL_ERROR"}
    assert "secret" not in res.text

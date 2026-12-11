from fastapi.testclient import TestClient

from app.main import create_app


def preflight(client, origin):
    return client.options(
        "/api/health",
        headers={"Origin": origin, "Access-Control-Request-Method": "GET"},
    )


def test_cors_allows_origins_from_env(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://tickets.example.com, https://admin.example.com")

    with TestClient(create_app()) as c:
        res = preflight(c, "https://admin.example.com")

    assert res.headers["access-control-allow-origin"] == "https://admin.example.com"


def test_cors_ignores_unknown_origins(monkeypatch):
    monkeypatch.setenv("CORS_ORIGINS", "https://tickets.example.com")

    with TestClient(create_app()) as c:
        res = preflight(c, "https://evil.example.com")

    assert "access-control-allow-origin" not in res.headers

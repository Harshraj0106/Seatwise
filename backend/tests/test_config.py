import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.config import Settings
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


def test_settings_require_a_jwt_secret(monkeypatch):
    monkeypatch.delenv("JWT_SECRET")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


def test_settings_reject_a_short_jwt_secret(monkeypatch):
    # RFC 7518: an HS256 key should be at least 256 bits.
    monkeypatch.setenv("JWT_SECRET", "too-short")

    with pytest.raises(ValidationError):
        Settings(_env_file=None)


@pytest.mark.parametrize(
    "given",
    [
        "postgres://u:p@db.example.com/app?sslmode=require",
        "postgresql://u:p@db.example.com/app?sslmode=require",
    ],
)
def test_hosted_postgres_urls_use_the_installed_psycopg_driver(monkeypatch, given):
    # Neon and Render hand out these schemes; SQLAlchemy would read them as psycopg2.
    monkeypatch.setenv("DATABASE_URL", given)

    assert Settings().database_url == "postgresql+psycopg://u:p@db.example.com/app?sslmode=require"


def test_explicit_driver_and_sqlite_urls_are_left_alone(monkeypatch):
    for url in ["postgresql+psycopg://u:p@h/app", "sqlite:///./dev.db"]:
        monkeypatch.setenv("DATABASE_URL", url)
        assert Settings().database_url == url

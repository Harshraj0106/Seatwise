from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.db import Base, make_engine
from app.main import create_app
from tests.helpers import bearer, register, set_role

SECRET = "test-secret-that-is-at-least-32-bytes-long"
NOW = datetime(2030, 6, 1, 10, 0, tzinfo=UTC)


class FakeClock:
    """Frozen time that tests can move forward, e.g. to make an event 'already started'."""

    def __init__(self, now=NOW):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, **delta):
        self.now += timedelta(**delta)


@pytest.fixture(autouse=True)
def _env(monkeypatch, tmp_path):
    # Anything that builds Settings() from the environment stays inside this test's folder.
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setenv("JWT_SECRET", SECRET)
    monkeypatch.setenv("BCRYPT_ROUNDS", "4")


@pytest.fixture
def settings(tmp_path):
    # Cost 4 keeps hashing fast in tests; production uses the default of 12.
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        jwt_secret=SECRET,
        bcrypt_rounds=4,
    )


@pytest.fixture
def engine(settings):
    # A fresh SQLite file per test: real persistence, no state shared between tests.
    eng = make_engine(settings.database_url)
    yield eng
    eng.dispose()


@pytest.fixture
def clock():
    return FakeClock()


@pytest.fixture
def app(settings, engine, clock):
    Base.metadata.create_all(engine)
    return create_app(settings, engine, clock)


@pytest.fixture
def client(app):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def user(client):
    """Auth headers for a regular user (Asha)."""
    return bearer(register(client).json()["access_token"])


@pytest.fixture
def admin(client, engine):
    """Auth headers for an admin. The token is issued before promotion; role is read per request."""
    token = register(client, email="admin@example.com", name="Admin").json()["access_token"]
    set_role(engine, "admin@example.com", "admin")
    return bearer(token)

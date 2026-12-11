from datetime import UTC, datetime, timedelta

import jwt
import pytest
from sqlalchemy import text

from app.security import make_token
from tests.conftest import SECRET
from tests.helpers import bearer, register

NOT_AUTHENTICATED = {"detail": "Not authenticated", "code": "NOT_AUTHENTICATED"}
INVALID_TOKEN = {"detail": "Invalid or expired token", "code": "INVALID_TOKEN"}


@pytest.fixture
def session(client):
    return register(client).json()


def test_me_returns_the_current_user(client, session):
    res = client.get("/api/auth/me", headers=bearer(session["access_token"]))

    assert res.status_code == 200
    assert res.json() == session["user"]


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Basic YXNoYTpwdw=="}])
def test_me_without_a_bearer_token_is_401(client, headers):
    res = client.get("/api/auth/me", headers=headers)

    assert res.status_code == 401
    assert res.json() == NOT_AUTHENTICATED
    assert res.headers["www-authenticate"] == "Bearer"


def _expired(user_id):
    return make_token(user_id, SECRET, 60, datetime.now(UTC) - timedelta(hours=2))


def _wrong_key(user_id):
    return make_token(user_id, "another-secret-that-is-also-32-bytes-long", 60, datetime.now(UTC))


def _unsigned(user_id):
    return jwt.encode({"sub": str(user_id)}, None, algorithm="none")


@pytest.mark.parametrize("forge", [lambda _: "not.a.jwt", _expired, _wrong_key, _unsigned])
def test_me_with_a_bad_token_is_401(client, session, forge):
    token = forge(session["user"]["id"])

    res = client.get("/api/auth/me", headers=bearer(token))

    assert res.status_code == 401
    assert res.json() == INVALID_TOKEN


def test_token_stops_working_once_the_user_is_deleted(client, session, engine):
    with engine.begin() as c:
        c.execute(text("delete from users"))

    res = client.get("/api/auth/me", headers=bearer(session["access_token"]))

    assert res.status_code == 401
    assert res.json() == INVALID_TOKEN

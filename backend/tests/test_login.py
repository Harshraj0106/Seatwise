import jwt
import pytest

from tests.conftest import SECRET
from tests.helpers import login, register

BAD_LOGIN = {"detail": "Invalid email or password", "code": "INVALID_CREDENTIALS"}


@pytest.fixture
def asha(client):
    return register(client).json()["user"]


def test_login_returns_a_token_for_the_user(client, asha):
    res = login(client, email="ASHA@example.com")

    assert res.status_code == 200
    body = res.json()
    assert body["user"] == asha
    assert jwt.decode(body["access_token"], SECRET, algorithms=["HS256"])["sub"] == str(asha["id"])


def test_login_with_a_wrong_password_is_rejected(client, asha):
    res = login(client, password="wrong-password")

    assert res.status_code == 401
    assert res.json() == BAD_LOGIN


def test_login_with_an_unknown_email_looks_the_same_as_a_wrong_password(client, asha):
    # Identical response, so the endpoint can't be used to discover who has an account.
    res = login(client, email="nobody@example.com")

    assert res.status_code == 401
    assert res.json() == BAD_LOGIN


def test_login_requires_both_fields(client):
    res = client.post("/api/auth/login", json={"email": "asha@example.com"})

    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["password"]

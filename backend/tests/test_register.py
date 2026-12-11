import bcrypt
import jwt
from sqlalchemy import text

from tests.conftest import SECRET

ASHA = {"email": "asha@example.com", "name": "Asha Rao", "password": "s3cret-pass"}


def register(client, **overrides):
    return client.post("/api/auth/register", json={**ASHA, **overrides})


def test_register_creates_a_regular_user_and_logs_them_in(client):
    res = register(client)

    assert res.status_code == 201
    body = res.json()
    user = body["user"]
    assert user == {"id": user["id"], "email": "asha@example.com", "name": "Asha Rao", "role": "user"}
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 3600
    claims = jwt.decode(body["access_token"], SECRET, algorithms=["HS256"])
    assert claims["sub"] == str(user["id"])


def test_register_stores_a_bcrypt_hash_not_the_password(client, engine):
    register(client)

    with engine.connect() as c:
        stored = c.execute(text("select password_hash from users")).scalar_one()

    assert stored != ASHA["password"]
    assert bcrypt.checkpw(ASHA["password"].encode(), stored.encode())


def test_register_lowercases_the_email(client):
    res = register(client, email="Asha@Example.COM")

    assert res.json()["user"]["email"] == "asha@example.com"


def test_register_rejects_an_email_that_is_taken_in_any_case(client):
    register(client)

    res = register(client, email="ASHA@example.com")

    assert res.status_code == 409
    assert res.json() == {
        "detail": "An account with this email already exists",
        "code": "EMAIL_TAKEN",
    }

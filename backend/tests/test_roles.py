import pytest

from app.deps import AdminUser
from tests.helpers import ASHA, bearer, register, set_role


@pytest.fixture
def app(app):
    # No real admin endpoint exists yet, so exercise the guard on a throwaway route.
    @app.get("/api/admin-only")
    def admin_only(user: AdminUser):
        return {"id": user.id}

    return app


@pytest.fixture
def token(client):
    return register(client).json()["access_token"]


def test_regular_user_gets_403(client, token):
    res = client.get("/api/admin-only", headers=bearer(token))

    assert res.status_code == 403
    assert res.json() == {"detail": "Admin access required", "code": "FORBIDDEN"}


def test_admin_gets_through(client, token, engine):
    set_role(engine, ASHA["email"], "admin")

    res = client.get("/api/admin-only", headers=bearer(token))

    assert res.status_code == 200


def test_demoted_admin_loses_access_with_the_same_token(client, token, engine):
    set_role(engine, ASHA["email"], "admin")
    set_role(engine, ASHA["email"], "user")

    res = client.get("/api/admin-only", headers=bearer(token))

    assert res.status_code == 403


def test_anonymous_gets_401_not_403(client):
    assert client.get("/api/admin-only").status_code == 401

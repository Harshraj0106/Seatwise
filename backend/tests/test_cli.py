import pytest

from app import cli
from tests.helpers import ASHA, bearer, login, register


@pytest.fixture(autouse=True)
def tables(app):
    # The CLI builds its own engine from DATABASE_URL, which conftest points at this test's DB.
    return app


def me(client, email, password):
    token = login(client, email, password).json()["access_token"]
    return client.get("/api/auth/me", headers=bearer(token)).json()


def test_create_admin_makes_a_new_admin_account(client, monkeypatch, capsys):
    monkeypatch.setenv("ADMIN_PASSWORD", "admin-pass-123")

    code = cli.main(["create-admin", "--email", "Boss@Example.com", "--name", "The Boss"])

    assert code == 0
    assert "Created admin boss@example.com" in capsys.readouterr().out
    assert me(client, "boss@example.com", "admin-pass-123")["role"] == "admin"


def test_create_admin_prompts_for_the_password_when_not_in_env(client, monkeypatch):
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.setattr(cli, "getpass", lambda prompt: "typed-pass-123")

    cli.main(["create-admin", "--email", "boss@example.com", "--name", "The Boss"])

    assert me(client, "boss@example.com", "typed-pass-123")["role"] == "admin"


def test_create_admin_promotes_an_existing_user_and_keeps_their_password(client, capsys):
    register(client)

    code = cli.main(["create-admin", "--email", ASHA["email"]])

    assert code == 0
    assert "Promoted asha@example.com to admin" in capsys.readouterr().out
    assert me(client, ASHA["email"], ASHA["password"])["role"] == "admin"


def test_create_admin_applies_the_register_rules(client, monkeypatch, capsys):
    monkeypatch.setenv("ADMIN_PASSWORD", "short")

    code = cli.main(["create-admin", "--email", "boss@example.com", "--name", "The Boss"])

    assert code == 1
    assert "password" in capsys.readouterr().err
    assert login(client, "boss@example.com", "short").status_code == 401

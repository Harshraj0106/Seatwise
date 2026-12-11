from datetime import UTC, datetime

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import cli
from app.models import Category, Event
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


def test_seed_adds_upcoming_demo_events_in_every_category(engine, capsys):
    code = cli.main(["seed"])

    assert code == 0
    assert f"Seeded {len(cli.DEMO_EVENTS)} events" in capsys.readouterr().out
    # The CLI runs on the real clock, so check the rows directly rather than via the fake-clock app.
    with Session(engine) as db:
        events = db.scalars(select(Event)).all()
    assert len(events) == len(cli.DEMO_EVENTS)
    assert all(e.starts_at > datetime.now(UTC) for e in events)
    assert {e.category for e in events} == set(Category)


def test_seed_is_safe_to_run_twice(client, capsys):
    cli.main(["seed"])
    capsys.readouterr()

    cli.main(["seed"])

    assert "Seeded 0 events" in capsys.readouterr().out

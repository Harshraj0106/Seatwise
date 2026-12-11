from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Category, Event
from tests.helpers import event_json


def test_admin_creates_an_event(client, admin):
    res = client.post("/api/events", json=event_json(), headers=admin)

    assert res.status_code == 201
    body = res.json()
    assert body == {
        "id": body["id"],
        "code": "NH7-PUNE-30",
        "name": "NH7 Weekender",
        "venue": "Mahalaxmi Lawns, Pune",
        "category": "concert",
        "starts_at": "2030-06-11T14:30:00Z",
        "price": "1499.00",
        "seats_available": 500,
    }


def test_creating_an_event_needs_a_token(client):
    assert client.post("/api/events", json=event_json()).status_code == 401


def test_regular_users_cannot_create_events(client, user):
    res = client.post("/api/events", json=event_json(), headers=user)

    assert res.status_code == 403
    assert res.json()["code"] == "FORBIDDEN"


def _event(code):
    return Event(
        code=code,
        name="Gig",
        venue="Hall",
        category=Category.concert,
        starts_at=datetime(2030, 7, 1, tzinfo=UTC),
        price=Decimal("10"),
        seats_available=1,
    )


def test_database_itself_rejects_duplicate_codes(app, engine):
    # Even code that skips the service layer can't create a duplicate.
    with Session(engine) as db:
        db.add_all([_event("DUP-1"), _event("DUP-1")])
        with pytest.raises(IntegrityError):
            db.commit()

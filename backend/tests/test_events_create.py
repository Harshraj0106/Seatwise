from datetime import UTC, datetime
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Category, Event
from tests.helpers import create_event, event_json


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


def test_start_time_with_an_offset_is_stored_in_utc(client, admin):
    res = client.post("/api/events", json=event_json(starts_at="2030-06-11T20:00:00+05:30"), headers=admin)

    assert res.json()["starts_at"] == "2030-06-11T14:30:00Z"


def test_code_is_trimmed_and_uppercased(client, admin):
    res = client.post("/api/events", json=event_json(code="  nh7-pune-30 "), headers=admin)

    assert res.json()["code"] == "NH7-PUNE-30"


@pytest.mark.parametrize(
    "overrides, field",
    [
        ({"starts_at": "2030-06-11T14:30:00"}, "starts_at"),  # no timezone
        ({"starts_at": "2030-05-31T10:00:00Z"}, "starts_at"),  # a day before the fake "now"
        ({"category": "opera"}, "category"),
        ({"price": -1}, "price"),
        ({"price": "10.999"}, "price"),
        ({"price": True}, "price"),
        ({"seats_available": -1}, "seats_available"),
        ({"seats_available": 1.5}, "seats_available"),
        ({"seats_available": "10"}, "seats_available"),
        ({"seats_available": True}, "seats_available"),
        ({"name": "   "}, "name"),
        ({"venue": ""}, "venue"),
        ({"code": "AB"}, "code"),
        ({"code": "NH7 PUNE"}, "code"),
        ({"code": "X" * 21}, "code"),
        ({"code": None}, "code"),
    ],
)
def test_invalid_event_input_is_rejected(client, admin, overrides, field):
    res = client.post("/api/events", json=event_json(**overrides), headers=admin)

    assert res.status_code == 422
    assert res.json()["code"] == "VALIDATION_ERROR"
    assert [e["field"] for e in res.json()["errors"]] == [field]


def test_free_events_and_zero_seats_are_allowed(client, admin):
    res = client.post("/api/events", json=event_json(price=0, seats_available=0), headers=admin)

    assert res.status_code == 201
    assert res.json()["price"] == "0.00"


def test_duplicate_code_is_a_409_with_a_readable_message(client, admin):
    create_event(client, admin)

    res = client.post("/api/events", json=event_json(code="nh7-pune-30", name="Other"), headers=admin)

    assert res.status_code == 409
    assert res.json() == {
        "detail": "Event code 'NH7-PUNE-30' is already in use",
        "code": "EVENT_CODE_TAKEN",
    }

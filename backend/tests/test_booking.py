import pytest
from sqlalchemy import text

from tests.helpers import book, create_event, seats_left


@pytest.fixture
def ev(client, admin):
    return create_event(client, admin, price="1499.00", seats_available=10)


def test_booking_takes_seats_and_records_the_booking(client, user, ev):
    res = book(client, user, ev["id"], 2)

    assert res.status_code == 201
    b = res.json()
    assert b == {
        "id": b["id"],
        "event": {k: ev[k] for k in ("id", "code", "name", "venue", "category", "starts_at")},
        "tickets": 2,
        "unit_price": "1499.00",
        "total_price": "2998.00",
        "status": "confirmed",
        "booked_at": "2030-06-01T10:00:00Z",
        "cancelled_at": None,
        "can_cancel": True,
    }
    assert seats_left(client, user, ev["id"]) == 8


def test_booking_is_stored_against_the_user(client, user, ev, engine):
    me = client.get("/api/auth/me", headers=user).json()

    book(client, user, ev["id"], 1)

    with engine.connect() as c:
        row = c.execute(text("select user_id, event_id, tickets from bookings")).one()
    assert tuple(row) == (me["id"], ev["id"], 1)


def test_booking_needs_a_token(client, ev):
    assert book(client, {}, ev["id"], 1).status_code == 401


def booking_count(engine):
    with engine.connect() as c:
        return c.execute(text("select count(*) from bookings")).scalar_one()


@pytest.mark.parametrize("tickets", [0, -1, 1.5, "2", True, None, 10**20])
def test_invalid_ticket_counts_are_rejected_and_change_nothing(client, user, ev, engine, tickets):
    res = book(client, user, ev["id"], tickets)

    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["tickets"]
    assert seats_left(client, user, ev["id"]) == 10
    assert booking_count(engine) == 0


def test_missing_ticket_count_is_rejected(client, user, ev):
    res = client.post(f"/api/events/{ev['id']}/book", json={}, headers=user)

    assert res.status_code == 422
    assert seats_left(client, user, ev["id"]) == 10

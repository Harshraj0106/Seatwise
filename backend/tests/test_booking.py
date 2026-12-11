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


def test_more_tickets_than_seats_is_a_409_and_changes_nothing(client, user, ev, engine):
    res = book(client, user, ev["id"], 11)

    assert res.status_code == 409
    assert res.json() == {"detail": "Only 10 seats left", "code": "NOT_ENOUGH_SEATS"}
    assert seats_left(client, user, ev["id"]) == 10
    assert booking_count(engine) == 0


def test_the_last_seats_can_be_booked_and_then_it_is_sold_out(client, user, ev):
    assert book(client, user, ev["id"], 10).status_code == 201
    assert seats_left(client, user, ev["id"]) == 0

    res = book(client, user, ev["id"], 1)

    assert res.status_code == 409
    assert res.json() == {"detail": "This event is sold out", "code": "NOT_ENOUGH_SEATS"}


# The fixture event starts 10 days 4h30m after the fake "now": test exactly then, and later.
@pytest.mark.parametrize("delta", [{"days": 10, "hours": 4, "minutes": 30}, {"days": 11}])
def test_an_event_that_has_started_cannot_be_booked(client, user, ev, clock, engine, delta):
    clock.advance(**delta)

    res = book(client, user, ev["id"], 1)

    assert res.status_code == 409
    assert res.json() == {"detail": "This event has already started", "code": "EVENT_STARTED"}
    with engine.connect() as c:
        assert c.execute(text("select seats_available from events")).scalar_one() == 10
    assert booking_count(engine) == 0


def test_booking_an_unknown_event_is_404(client, user):
    assert book(client, user, 999, 1).json()["code"] == "EVENT_NOT_FOUND"


def test_booking_a_deleted_event_is_404(client, user, admin, ev):
    client.delete(f"/api/events/{ev['id']}", headers=admin)

    res = book(client, user, ev["id"], 1)

    assert res.status_code == 404

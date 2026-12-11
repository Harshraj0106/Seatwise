import pytest
from sqlalchemy import text

from app.repos import events as events_repo
from tests.helpers import bearer, book, create_event, register, seats_left


@pytest.fixture
def ev(client, admin):
    return create_event(client, admin, seats_available=10)


@pytest.fixture
def booking(client, user, ev):
    return book(client, user, ev["id"], 4).json()


def cancel(client, headers, booking_id):
    return client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)


def status(engine):
    with engine.connect() as c:
        return c.execute(text("select status from bookings")).scalar_one()


def test_owner_cancels_and_the_seats_go_back(client, user, ev, booking, clock):
    clock.advance(hours=2)

    res = cancel(client, user, booking["id"])

    assert res.status_code == 200
    assert res.json() == {
        **booking,
        "status": "cancelled",
        "cancelled_at": "2030-06-01T12:00:00Z",
        "can_cancel": False,
    }
    assert seats_left(client, user, ev["id"]) == 10


def test_cancelled_bookings_stay_in_my_bookings(client, user, booking):
    cancel(client, user, booking["id"])

    [b] = client.get("/api/bookings/me", headers=user).json()
    assert b["status"] == "cancelled"


def test_someone_elses_booking_cannot_be_cancelled(client, admin, ev, booking, engine):
    bob = bearer(register(client, email="bob@example.com", name="Bob").json()["access_token"])

    for headers in (bob, admin):  # not even an admin: only the person who booked
        res = cancel(client, headers, booking["id"])
        assert res.status_code == 403
        assert res.json() == {"detail": "You can only cancel your own bookings", "code": "NOT_BOOKING_OWNER"}

    assert status(engine) == "confirmed"
    assert seats_left(client, admin, ev["id"]) == 6


def test_a_booking_cannot_be_cancelled_twice(client, user, ev, booking):
    cancel(client, user, booking["id"])

    res = cancel(client, user, booking["id"])

    assert res.status_code == 409
    assert res.json() == {"detail": "This booking is already cancelled", "code": "ALREADY_CANCELLED"}
    assert seats_left(client, user, ev["id"]) == 10  # returned once, not twice


def test_no_cancelling_once_the_event_has_started(client, user, booking, clock, engine):
    clock.advance(days=11)

    res = cancel(client, user, booking["id"])

    assert res.status_code == 409
    assert res.json()["code"] == "EVENT_STARTED"
    assert status(engine) == "confirmed"


def test_cancelling_an_unknown_booking_is_404(client, user):
    res = cancel(client, user, 999)

    assert res.status_code == 404
    assert res.json()["code"] == "BOOKING_NOT_FOUND"


def test_cancel_needs_a_token(client, booking):
    assert cancel(client, {}, booking["id"]).status_code == 401


def test_cancel_is_all_or_nothing(client, user, ev, booking, engine, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("database went away")

    monkeypatch.setattr(events_repo, "give_back_seats", broken)

    with pytest.raises(RuntimeError):
        cancel(client, user, booking["id"])

    # The status change was rolled back with the failed seat return.
    assert status(engine) == "confirmed"
    with engine.connect() as c:
        assert c.execute(text("select seats_available from events")).scalar_one() == 6

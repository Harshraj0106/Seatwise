import pytest

from tests.helpers import at, create_event


@pytest.fixture
def events(client, admin):
    """Three upcoming events created out of date order."""
    return {
        name: create_event(client, admin, code=f"EV-{name.upper()}", name=name, starts_at=at(days=days))
        for name, days in [("later", 10), ("soonest", 2), ("middle", 5)]
    }


def names(res):
    return [e["name"] for e in res.json()]


def test_any_logged_in_user_sees_upcoming_events_soonest_first(client, user, events):
    res = client.get("/api/events", headers=user)

    assert res.status_code == 200
    assert names(res) == ["soonest", "middle", "later"]


def test_events_that_have_started_drop_off_the_list(client, user, admin, clock, events):
    create_event(client, admin, code="EV-SOON", name="starts in an hour", starts_at=at(hours=1))

    clock.advance(hours=1)

    # Starting exactly now counts as started.
    assert "starts in an hour" not in names(client.get("/api/events", headers=user))


def test_sold_out_events_stay_listed(client, user, admin):
    create_event(client, admin, code="EV-FULL", name="full", seats_available=0)

    assert names(client.get("/api/events", headers=user)) == ["full"]


def test_listing_events_needs_a_token(client):
    assert client.get("/api/events").status_code == 401


def test_get_one_event_by_id(client, user, events):
    ev = events["middle"]

    res = client.get(f"/api/events/{ev['id']}", headers=user)

    assert res.status_code == 200
    assert res.json() == ev


def test_get_an_unknown_event_is_404(client, user):
    res = client.get("/api/events/999", headers=user)

    assert res.status_code == 404
    assert res.json() == {"detail": "Event not found", "code": "EVENT_NOT_FOUND"}

import pytest

from tests.helpers import book, create_event, seats_left


@pytest.fixture
def ev(client, admin):
    return create_event(client, admin, seats_available=10)


def add(client, headers, event_id, seats):
    return client.post(f"/api/events/{event_id}/add-seats", json={"seats": seats}, headers=headers)


def test_admin_adds_seats(client, admin, ev):
    res = add(client, admin, ev["id"], 50)

    assert res.status_code == 200
    assert res.json() == {**ev, "seats_available": 60}


def test_a_sold_out_event_can_be_booked_again_after_adding_seats(client, admin, user, ev):
    book(client, user, ev["id"], 10)

    add(client, admin, ev["id"], 5)

    assert book(client, user, ev["id"], 5).status_code == 201


@pytest.mark.parametrize("seats", [0, -5, 2.5, "10", True, None, 100_001])
def test_seats_must_be_a_positive_whole_number(client, admin, ev, seats):
    res = add(client, admin, ev["id"], seats)

    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["seats"]
    assert seats_left(client, admin, ev["id"]) == 10


def test_adding_seats_to_a_started_event_is_a_409(client, admin, ev, clock):
    clock.advance(days=11)

    res = add(client, admin, ev["id"], 5)

    assert res.status_code == 409
    assert res.json()["code"] == "EVENT_STARTED"


def test_adding_seats_to_a_missing_or_deleted_event_is_404(client, admin, ev):
    client.delete(f"/api/events/{ev['id']}", headers=admin)

    assert add(client, admin, ev["id"], 5).status_code == 404
    assert add(client, admin, 999, 5).status_code == 404


def test_only_admins_can_add_seats(client, user, ev):
    assert add(client, user, ev["id"], 5).status_code == 403
    assert add(client, {}, ev["id"], 5).status_code == 401

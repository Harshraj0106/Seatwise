import pytest

from tests.helpers import bearer, book, create_event, register, update_json


@pytest.fixture
def ev(client, admin):
    return create_event(client, admin, price="1499.00", seats_available=100)


@pytest.fixture
def bob(client):
    return bearer(register(client, email="bob@example.com", name="Bob").json()["access_token"])


def mine(client, headers):
    res = client.get("/api/bookings/me", headers=headers)
    assert res.status_code == 200, res.text
    return res.json()


def test_lists_only_my_bookings_newest_first(client, user, bob, ev, clock):
    first = book(client, user, ev["id"], 1).json()
    clock.advance(hours=1)
    second = book(client, user, ev["id"], 2).json()
    book(client, bob, ev["id"], 3)

    assert [b["id"] for b in mine(client, user)] == [second["id"], first["id"]]
    assert [b["tickets"] for b in mine(client, bob)] == [3]


def test_no_bookings_is_an_empty_list(client, user):
    assert mine(client, user) == []


def test_bookings_for_a_started_event_stay_listed_but_cannot_be_cancelled(client, user, ev, clock):
    book(client, user, ev["id"], 1)

    clock.advance(days=11)

    [b] = mine(client, user)
    assert b["status"] == "confirmed"
    assert b["can_cancel"] is False


def test_a_later_price_change_does_not_alter_existing_bookings(client, admin, user, ev):
    book(client, user, ev["id"], 2)

    client.put(f"/api/events/{ev['id']}", json=update_json(price="2000.00"), headers=admin)
    book(client, user, ev["id"], 1)

    newer, older = mine(client, user)
    assert (older["unit_price"], older["total_price"]) == ("1499.00", "2998.00")
    assert (newer["unit_price"], newer["total_price"]) == ("2000.00", "2000.00")


def test_totals_are_exact_decimals(client, admin, user):
    ev = create_event(client, admin, code="CHEAP", price="33.33")

    book(client, user, ev["id"], 3)

    assert mine(client, user)[0]["total_price"] == "99.99"


def test_my_bookings_needs_a_token(client):
    assert client.get("/api/bookings/me").status_code == 401

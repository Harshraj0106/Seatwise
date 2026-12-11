import pytest

from tests.helpers import at, create_event, update_json


@pytest.fixture
def ev(client, admin):
    return create_event(client, admin)


def put(client, headers, event_id, **overrides):
    return client.put(f"/api/events/{event_id}", json=update_json(**overrides), headers=headers)


def test_admin_updates_an_event_keeping_its_own_code(client, admin, ev):
    res = put(client, admin, ev["id"], name="NH7 Weekender 2030", price="1799.50")

    assert res.status_code == 200
    assert res.json() == {**ev, "name": "NH7 Weekender 2030", "price": "1799.50"}


def test_taking_another_events_code_is_a_409(client, admin, ev):
    other = create_event(client, admin, code="SUNBURN-GOA")

    res = put(client, admin, other["id"], code="nh7-pune-30")

    assert res.status_code == 409
    assert res.json()["code"] == "EVENT_CODE_TAKEN"


def test_seats_cannot_be_set_through_update(client, admin, ev):
    res = client.put(f"/api/events/{ev['id']}", json={**update_json(), "seats_available": 9}, headers=admin)

    assert res.status_code == 422
    assert [e["field"] for e in res.json()["errors"]] == ["seats_available"]


def test_moving_the_start_into_the_past_is_rejected(client, admin, ev):
    res = put(client, admin, ev["id"], starts_at=at(hours=-1))

    assert res.status_code == 422
    assert res.json()["errors"][0]["field"] == "starts_at"


def test_a_started_event_can_still_be_corrected_if_its_start_is_unchanged(client, admin, clock, ev):
    clock.advance(days=30)

    res = put(client, admin, ev["id"], name="NH7 (typo fixed)")

    assert res.status_code == 200


def test_update_validates_fields_like_create(client, admin, ev):
    res = put(client, admin, ev["id"], name="  ")

    assert res.status_code == 422


def test_updating_an_unknown_event_is_404(client, admin):
    assert put(client, admin, 999).status_code == 404


def test_only_admins_can_update(client, user, ev):
    assert put(client, user, ev["id"]).status_code == 403
    assert put(client, {}, ev["id"]).status_code == 401

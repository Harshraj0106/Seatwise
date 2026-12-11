import pytest
from sqlalchemy import text

from tests.helpers import book, create_event, event_json, update_json


@pytest.fixture
def ev(client, admin):
    return create_event(client, admin)


def delete(client, headers, event_id):
    return client.delete(f"/api/events/{event_id}", headers=headers)


def test_admin_deletes_an_event(client, admin, ev):
    res = delete(client, admin, ev["id"])

    assert res.status_code == 204
    assert res.content == b""


def test_a_deleted_event_disappears_everywhere(client, admin, user, ev):
    delete(client, admin, ev["id"])

    assert client.get("/api/events", headers=user).json() == []
    assert client.get(f"/api/events/{ev['id']}", headers=user).status_code == 404
    assert client.put(f"/api/events/{ev['id']}", json=update_json(), headers=admin).status_code == 404
    assert delete(client, admin, ev["id"]).status_code == 404


def test_delete_keeps_the_row_for_booking_history(client, admin, ev, engine):
    delete(client, admin, ev["id"])

    with engine.connect() as c:
        deleted_at = c.execute(text("select deleted_at from events")).scalar_one()
    assert deleted_at is not None


def test_a_deleted_events_code_stays_reserved(client, admin, ev):
    delete(client, admin, ev["id"])

    res = client.post("/api/events", json=event_json(), headers=admin)

    assert res.status_code == 409


def test_only_admins_can_delete(client, user, ev):
    assert delete(client, user, ev["id"]).status_code == 403
    assert delete(client, {}, ev["id"]).status_code == 401


def test_deleting_an_unknown_event_is_404(client, admin):
    assert delete(client, admin, 999).status_code == 404


def test_deleting_an_event_cancels_its_confirmed_bookings(client, admin, user, ev, clock):
    kept = book(client, user, ev["id"], 2).json()
    earlier = book(client, user, ev["id"], 1).json()
    client.post(f"/api/bookings/{earlier['id']}/cancel", headers=user)
    clock.advance(hours=3)

    delete(client, admin, ev["id"])

    by_id = {b["id"]: b for b in client.get("/api/bookings/me", headers=user).json()}
    assert by_id[kept["id"]]["status"] == "cancelled"
    assert by_id[kept["id"]]["cancelled_at"] == "2030-06-01T13:00:00Z"
    assert by_id[kept["id"]]["can_cancel"] is False
    assert by_id[kept["id"]]["event"]["name"] == ev["name"]  # history keeps the event details
    # A booking the user had already cancelled keeps its original cancellation time.
    assert by_id[earlier["id"]]["cancelled_at"] == "2030-06-01T10:00:00Z"

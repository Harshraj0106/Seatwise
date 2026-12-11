from datetime import UTC, datetime, timedelta

from sqlalchemy import text

# The fake clock's starting point (see FakeClock in conftest).
NOW = datetime(2030, 6, 1, 10, 0, tzinfo=UTC)

ASHA = {"email": "asha@example.com", "name": "Asha Rao", "password": "s3cret-pass"}


def register(client, **overrides):
    return client.post("/api/auth/register", json={**ASHA, **overrides})


def login(client, email=ASHA["email"], password=ASHA["password"]):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def set_role(engine, email, role):
    with engine.begin() as c:
        c.execute(text("update users set role = :r where email = :e"), {"r": role, "e": email})


def event_json(**overrides):
    return {
        "code": "NH7-PUNE-30",
        "name": "NH7 Weekender",
        "venue": "Mahalaxmi Lawns, Pune",
        "category": "concert",
        "starts_at": "2030-06-11T14:30:00Z",
        "price": 1499,
        "seats_available": 500,
        **overrides,
    }


def create_event(client, headers, **overrides):
    res = client.post("/api/events", json=event_json(**overrides), headers=headers)
    assert res.status_code == 201, res.text
    return res.json()


def at(**delta):
    """ISO start time relative to the fake clock, e.g. at(days=2)."""
    return (NOW + timedelta(**delta)).isoformat()


def update_json(**overrides):
    # PUT replaces every editable field; seats change only through add-seats and bookings.
    body = event_json(**overrides)
    body.pop("seats_available")
    return body


def book(client, headers, event_id, tickets):
    return client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)


def seats_left(client, headers, event_id):
    return client.get(f"/api/events/{event_id}", headers=headers).json()["seats_available"]

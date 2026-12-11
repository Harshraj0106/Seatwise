from sqlalchemy import text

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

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

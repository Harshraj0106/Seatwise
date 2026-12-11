"""Race tests against a real PostgreSQL. SQLite serialises every write, so it can't show a race.

    TEST_DATABASE_URL=postgresql+psycopg://tickets:tickets@localhost:5432/tickets pytest -m postgres

Each test drops and recreates the tables, so point it at a throwaway database.
"""

import os
import threading
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from app.db import Base
from app.errors import Conflict
from app.models import Booking, Category, Event, User
from app.services import bookings

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = [
    pytest.mark.postgres,
    pytest.mark.skipif(not URL, reason="set TEST_DATABASE_URL to a throwaway PostgreSQL database"),
]

NOW = datetime(2030, 6, 1, 10, 0, tzinfo=UTC)
CROWD = 20


@pytest.fixture
def pg():
    engine = create_engine(URL, pool_size=CROWD + 5)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield sessionmaker(engine, expire_on_commit=False)
    Base.metadata.drop_all(engine)
    engine.dispose()


def seed(Session, seats):
    with Session() as db:
        users = [User(email=f"u{i}@example.com", name=f"U{i}", password_hash="x") for i in range(CROWD)]
        event = Event(
            code="RACE", name="Race", venue="Here", category=Category.concert,
            starts_at=NOW + timedelta(days=1), price=Decimal("100"), seats_available=seats,
        )
        db.add_all([*users, event])
        db.commit()
        return [u.id for u in users], event.id


def race(n, attempt):
    """Run attempt(i) on n threads released at the same moment; collect "ok" or the error code."""
    gate = threading.Barrier(n)
    results = [None] * n

    def run(i):
        gate.wait()
        try:
            attempt(i)
            results[i] = "ok"
        except Conflict as e:
            results[i] = e.code

    threads = [threading.Thread(target=run, args=(i,)) for i in range(n)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def booker(Session, user_ids, event_id, tickets):
    def attempt(i):
        with Session() as db:
            bookings.book(db, db.get(User, user_ids[i]), event_id, tickets, NOW)

    return attempt


def totals(Session, event_id):
    with Session() as db:
        seats = db.get(Event, event_id).seats_available
        sold = db.scalar(
            select(func.coalesce(func.sum(Booking.tickets), 0)).where(Booking.status == "confirmed")
        )
        return seats, sold


def test_twenty_buyers_racing_for_five_seats_never_oversell(pg):
    user_ids, event_id = seed(pg, seats=5)

    results = race(CROWD, booker(pg, user_ids, event_id, 1))

    assert results.count("ok") == 5
    assert results.count("NOT_ENOUGH_SEATS") == CROWD - 5
    assert totals(pg, event_id) == (0, 5)


def test_multi_ticket_requests_never_leave_seats_negative(pg):
    user_ids, event_id = seed(pg, seats=7)

    results = race(CROWD, booker(pg, user_ids, event_id, 2))

    assert results.count("ok") == 3
    assert totals(pg, event_id) == (1, 6)


def test_parallel_cancels_of_one_booking_return_its_seats_once(pg):
    user_ids, event_id = seed(pg, seats=10)
    with pg() as db:
        booking_id = bookings.book(db, db.get(User, user_ids[0]), event_id, 3, NOW).id

    def attempt(_):
        with pg() as db:
            bookings.cancel(db, db.get(User, user_ids[0]), booking_id, NOW)

    results = race(10, attempt)

    assert results.count("ok") == 1
    assert results.count("ALREADY_CANCELLED") == 9
    assert totals(pg, event_id) == (10, 0)

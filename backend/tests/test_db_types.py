from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal

import pytest
from sqlalchemy import Column, Integer, MetaData, Table, insert, select
from sqlalchemy.exc import StatementError

from app.db import Money, UTCDateTime

IST = timezone(timedelta(hours=5, minutes=30))

# A throwaway table, kept off the app's metadata so migrations never see it.
meta = MetaData()
things = Table(
    "things",
    meta,
    Column("id", Integer, primary_key=True),
    Column("price", Money),
    Column("at", UTCDateTime),
)


@pytest.fixture
def conn(engine):
    meta.create_all(engine)
    with engine.begin() as c:
        yield c


def test_money_round_trips_exactly(conn):
    conn.execute(insert(things).values(id=1, price=Decimal("33.33")))

    assert conn.scalar(select(things.c.price)) == Decimal("33.33")


def test_money_is_stored_as_integer_paise(conn):
    conn.execute(insert(things).values(id=1, price=Decimal("1499.5")))

    assert conn.exec_driver_sql("select price from things").scalar() == 149950


def test_money_refuses_to_round_sub_paise_values(conn):
    with pytest.raises(StatementError):
        conn.execute(insert(things).values(id=1, price=Decimal("10.999")))


def test_money_comparisons_work_in_sql(conn):
    conn.execute(insert(things), [{"id": 1, "price": Decimal("99.99")}, {"id": 2, "price": Decimal("100")}])

    rows = conn.scalars(select(things.c.price).where(things.c.price >= Decimal("100"))).all()

    assert rows == [Decimal("100.00")]


def test_datetime_is_stored_and_returned_in_utc(conn):
    conn.execute(insert(things).values(id=1, at=datetime(2026, 12, 20, 20, 0, tzinfo=IST)))

    got = conn.scalar(select(things.c.at))

    assert got == datetime(2026, 12, 20, 14, 30, tzinfo=UTC)
    assert got.tzinfo == UTC


def test_datetime_rejects_naive_values(conn):
    with pytest.raises(StatementError):
        conn.execute(insert(things).values(id=1, at=datetime(2026, 12, 20, 20, 0)))


def test_datetime_comparisons_ignore_the_input_offset(conn):
    # 10:00 IST is 04:30 UTC, so only the 06:00 UTC row is after 05:00 UTC.
    conn.execute(
        insert(things),
        [
            {"id": 1, "at": datetime(2026, 12, 20, 10, 0, tzinfo=IST)},
            {"id": 2, "at": datetime(2026, 12, 20, 6, 0, tzinfo=UTC)},
        ],
    )

    cutoff = datetime(2026, 12, 20, 5, 0, tzinfo=UTC)
    ids = conn.scalars(select(things.c.id).where(things.c.at > cutoff)).all()

    assert ids == [2]

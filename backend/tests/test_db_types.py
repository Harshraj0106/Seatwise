from decimal import Decimal

import pytest
from sqlalchemy import Column, Integer, MetaData, Table, insert, select
from sqlalchemy.exc import StatementError

from app.db import Money

# A throwaway table, kept off the app's metadata so migrations never see it.
meta = MetaData()
things = Table(
    "things",
    meta,
    Column("id", Integer, primary_key=True),
    Column("price", Money),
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

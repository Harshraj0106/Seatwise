from decimal import Decimal

from sqlalchemy import Integer, create_engine
from sqlalchemy.types import TypeDecorator

CENT = Decimal("0.01")


def make_engine(url: str):
    # FastAPI runs sync endpoints in a threadpool, so a SQLite connection may hop threads.
    args = {"check_same_thread": False} if url.startswith("sqlite") else {}
    return create_engine(url, connect_args=args)


class Money(TypeDecorator):
    """Decimal in Python, integer paise in the database.

    SQLite has no exact decimal type (SQLAlchemy would fall back to REAL), so storing minor
    units keeps prices, totals and range filters exact on SQLite and Postgres alike.
    """

    impl = Integer
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        value = Decimal(value)
        # Refuse rather than round: silently dropping a fraction of money is a bug.
        if value != value.quantize(CENT):
            raise ValueError(f"{value} has more than 2 decimal places")
        return int(value * 100)

    def process_result_value(self, value, dialect):
        return None if value is None else Decimal(value).scaleb(-2)

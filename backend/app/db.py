from datetime import UTC
from decimal import Decimal

from sqlalchemy import DateTime, Integer, create_engine, event
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.types import TypeDecorator

CENT = Decimal("0.01")


def make_engine(url: str):
    if not url.startswith("sqlite"):
        return create_engine(url)

    # FastAPI runs sync endpoints in a threadpool, so a SQLite connection may hop threads.
    engine = create_engine(url, connect_args={"check_same_thread": False})

    @event.listens_for(engine, "connect")
    def _fk_on(conn, _):
        # SQLite ignores foreign keys unless each connection opts in.
        conn.execute("PRAGMA foreign_keys=ON")

    return engine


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


class UTCDateTime(TypeDecorator):
    """Timezone-aware datetimes, always stored and returned in UTC.

    SQLite keeps datetimes as offset-less text, so values are normalised to UTC before
    writing (making text comparison correct) and tagged as UTC again on the way out.
    """

    impl = DateTime(timezone=True)
    cache_ok = True

    def process_bind_param(self, value, dialect):
        if value is None:
            return None
        if value.tzinfo is None:
            raise ValueError("naive datetime: a timezone is required")
        value = value.astimezone(UTC)
        return value.replace(tzinfo=None) if dialect.name == "sqlite" else value

    def process_result_value(self, value, dialect):
        if value is None:
            return None
        return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


class Base(DeclarativeBase):
    pass

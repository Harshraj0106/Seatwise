from datetime import UTC, datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, Enum, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base, Money, UTCDateTime


def _now() -> datetime:
    return datetime.now(UTC)


class Category(StrEnum):
    concert = "concert"
    conference = "conference"
    sports = "sports"
    theatre = "theatre"


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("price_minor >= 0", name="price_not_negative"),
        # Last line of defence against overselling, whatever the code above it does.
        CheckConstraint("seats_available >= 0", name="seats_not_negative"),
        Index("ix_events_category_starts_at", "category", "starts_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str] = mapped_column(String(200))
    venue: Mapped[str] = mapped_column(String(200))
    category: Mapped[Category] = mapped_column(
        Enum(Category, native_enum=False, create_constraint=True, length=20)
    )
    starts_at: Mapped[datetime] = mapped_column(UTCDateTime, index=True)
    # Stored as integer paise (see Money); the column name says so for anyone reading raw SQL.
    price: Mapped[Decimal] = mapped_column("price_minor", Money)
    seats_available: Mapped[int]
    # Soft delete: the row stays so bookings keep their event, and its code stays reserved.
    deleted_at: Mapped[datetime | None] = mapped_column(UTCDateTime)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=_now, onupdate=_now)

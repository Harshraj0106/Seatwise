from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import CheckConstraint, Enum, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base, Money, UTCDateTime
from app.models.event import Event


class BookingStatus(StrEnum):
    confirmed = "confirmed"
    cancelled = "cancelled"


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("tickets > 0", name="tickets_positive"),
        # "My bookings" lists one user's bookings newest first.
        Index("ix_bookings_user_booked_at", "user_id", "booked_at"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), index=True)
    tickets: Mapped[int]
    # Snapshot of the price when booked, so later price edits never change old bookings.
    unit_price: Mapped[Decimal] = mapped_column("unit_price_minor", Money)
    total_price: Mapped[Decimal] = mapped_column("total_price_minor", Money)
    status: Mapped[BookingStatus] = mapped_column(
        Enum(BookingStatus, native_enum=False, create_constraint=True, length=10)
    )
    booked_at: Mapped[datetime] = mapped_column(UTCDateTime)
    cancelled_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    event: Mapped[Event] = relationship(lazy="joined")

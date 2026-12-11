from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus


def add(db: Session, booking: Booking) -> Booking:
    db.add(booking)
    db.flush()
    return booking


def for_user(db: Session, user_id: int) -> list[Booking]:
    query = (
        select(Booking)
        .where(Booking.user_id == user_id)
        .order_by(Booking.booked_at.desc(), Booking.id.desc())
    )
    return list(db.scalars(query))


def get(db: Session, booking_id: int) -> Booking | None:
    return db.get(Booking, booking_id)


def mark_cancelled(db: Session, booking_id: int, now: datetime) -> int | None:
    """Flip a confirmed booking to cancelled; returns its tickets, or None if it wasn't confirmed.

    Conditional on status so two parallel cancels can't both succeed and return seats twice.
    """
    stmt = (
        update(Booking)
        .where(Booking.id == booking_id, Booking.status == BookingStatus.confirmed)
        .values(status=BookingStatus.cancelled, cancelled_at=now)
        .returning(Booking.tickets)
        .execution_options(synchronize_session="fetch")
    )
    return db.scalar(stmt)


def cancel_all_for_event(db: Session, event_id: int, now: datetime) -> None:
    stmt = (
        update(Booking)
        .where(Booking.event_id == event_id, Booking.status == BookingStatus.confirmed)
        .values(status=BookingStatus.cancelled, cancelled_at=now)
        .execution_options(synchronize_session="fetch")
    )
    db.execute(stmt)

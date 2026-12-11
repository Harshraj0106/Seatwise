from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Booking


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

from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Booking, BookingStatus, User
from app.repos import bookings, events
from app.schemas.booking import BookingOut


def to_out(b: Booking, now: datetime) -> BookingOut:
    data = {f: getattr(b, f) for f in BookingOut.model_fields if f != "can_cancel"}
    data["can_cancel"] = (
        b.status == BookingStatus.confirmed
        and b.event.deleted_at is None
        and b.event.starts_at > now
    )
    return BookingOut.model_validate(data)


def book(db: Session, user: User, event_id: int, tickets: int, now: datetime) -> BookingOut:
    price = events.take_seats(db, event_id, tickets, now)
    booking = bookings.add(
        db,
        Booking(
            user_id=user.id,
            event_id=event_id,
            tickets=tickets,
            unit_price=price,
            total_price=price * tickets,
            status=BookingStatus.confirmed,
            booked_at=now,
        ),
    )
    db.commit()
    db.refresh(booking)
    return to_out(booking, now)

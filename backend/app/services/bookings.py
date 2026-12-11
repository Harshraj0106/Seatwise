from datetime import datetime

from sqlalchemy.orm import Session

from app.errors import AppError, Conflict, NotFound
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


def _refusal(db: Session, event_id: int, now: datetime) -> AppError:
    # Only reached after the atomic UPDATE matched nothing; this read just explains why.
    event = events.get(db, event_id)
    if event is None:
        return NotFound("Event not found", "EVENT_NOT_FOUND")
    if event.starts_at <= now:
        return Conflict("This event has already started", "EVENT_STARTED")
    if event.seats_available == 0:
        return Conflict("This event is sold out", "NOT_ENOUGH_SEATS")
    return Conflict(f"Only {event.seats_available} seats left", "NOT_ENOUGH_SEATS")


def book(db: Session, user: User, event_id: int, tickets: int, now: datetime) -> BookingOut:
    price = events.take_seats(db, event_id, tickets, now)
    if price is None:
        raise _refusal(db, event_id, now)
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


def mine(db: Session, user: User, now: datetime) -> list[BookingOut]:
    return [to_out(b, now) for b in bookings.for_user(db, user.id)]

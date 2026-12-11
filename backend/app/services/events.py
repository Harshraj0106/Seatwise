from contextlib import contextmanager
from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflict, Invalid, NotFound
from app.models import Event
from app.repos import bookings, events
from app.schemas.event import EventIn, EventUpdate, SearchQuery


@contextmanager
def _unique_code(db: Session, code: str):
    """Write and commit; a clash on the unique code index becomes a 409.

    The index decides rather than a pre-check, which two admins could both pass at once.
    """
    try:
        yield
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict(f"Event code '{code}' is already in use", "EVENT_CODE_TAKEN") from None


def create(db: Session, data: EventIn, now: datetime) -> Event:
    if data.starts_at <= now:
        raise Invalid("starts_at", "Event must start in the future")
    with _unique_code(db, data.code):
        event = events.add(db, Event(**data.model_dump()))
    return event


def update(db: Session, event_id: int, data: EventUpdate, now: datetime) -> Event:
    event = get(db, event_id)
    # Only a new start time must be in the future, so a started event's typo can still be fixed.
    if data.starts_at != event.starts_at and data.starts_at <= now:
        raise Invalid("starts_at", "Event must start in the future")
    with _unique_code(db, data.code):
        for field, value in data.model_dump().items():
            setattr(event, field, value)
        db.flush()
    return event


def delete(db: Session, event_id: int, now: datetime) -> None:
    # Soft delete (plan D1): the event is hidden, its confirmed bookings are cancelled in the
    # same transaction, and every booking keeps pointing at the event for history.
    get(db, event_id).deleted_at = now
    bookings.cancel_all_for_event(db, event_id, now)
    db.commit()


def get(db: Session, event_id: int) -> Event:
    event = events.get(db, event_id)
    if event is None:
        raise NotFound("Event not found", "EVENT_NOT_FOUND")
    return event


def upcoming(db: Session, now: datetime) -> list[Event]:
    return events.upcoming(db, now)


def search(db: Session, f: SearchQuery, now: datetime) -> list[Event]:
    if f.min_price is not None and f.max_price is not None and f.min_price > f.max_price:
        raise Invalid("max_price", "max_price must not be below min_price")
    if f.date_from and f.date_to and f.date_from > f.date_to:
        raise Invalid("date_to", "date_to must not be before date_from")
    return events.search(db, now, f)


def add_seats(db: Session, event_id: int, seats: int, now: datetime) -> Event:
    if not events.add_seats(db, event_id, seats, now):
        get(db, event_id)  # 404 if it doesn't exist; otherwise it has started
        raise Conflict("This event has already started", "EVENT_STARTED")
    db.commit()
    return get(db, event_id)

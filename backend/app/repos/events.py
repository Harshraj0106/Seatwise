from datetime import datetime
from decimal import Decimal

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models import Event
from app.schemas.event import SearchQuery


def add(db: Session, event: Event) -> Event:
    db.add(event)
    db.flush()
    return event


# Every read goes through this so a deleted event can't leak into any endpoint.
live = select(Event).where(Event.deleted_at.is_(None))


def get(db: Session, event_id: int) -> Event | None:
    return db.scalar(live.where(Event.id == event_id))


def _contains(text: str) -> str:
    # Escape LIKE wildcards so searching "100%" means the literal text, not "100 then anything".
    text = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{text}%"


def search(db: Session, now: datetime, f: SearchQuery) -> list[Event]:
    query = live.where(Event.starts_at > now)
    if f.q:
        query = query.where(Event.name.ilike(_contains(f.q), escape="\\"))
    if f.venue:
        query = query.where(Event.venue.ilike(_contains(f.venue), escape="\\"))
    if f.category:
        query = query.where(Event.category == f.category)
    if f.date_from:
        query = query.where(Event.starts_at >= f.date_from)
    if f.date_to:
        query = query.where(Event.starts_at <= f.date_to)
    if f.min_price is not None:
        query = query.where(Event.price >= f.min_price)
    if f.max_price is not None:
        query = query.where(Event.price <= f.max_price)
    return list(db.scalars(query.order_by(Event.starts_at, Event.id)))


def upcoming(db: Session, now: datetime) -> list[Event]:
    return search(db, now, SearchQuery())


def take_seats(db: Session, event_id: int, tickets: int, now: datetime) -> Decimal | None:
    """Atomically take seats from a live, not-yet-started event; returns its price, or None.

    Check and decrement are one conditional UPDATE, so there is no gap between reading the
    seat count and writing it. On Postgres a concurrent booking for the same event waits on
    the row lock, then re-checks seats_available >= tickets against the committed value,
    so two requests can never both take the last seats.
    """
    stmt = (
        update(Event)
        .where(
            Event.id == event_id,
            Event.deleted_at.is_(None),
            Event.starts_at > now,
            Event.seats_available >= tickets,
        )
        .values(seats_available=Event.seats_available - tickets)
        .returning(Event.price)
        .execution_options(synchronize_session="fetch")
    )
    return db.scalar(stmt)


def add_seats(db: Session, event_id: int, seats: int, now: datetime) -> bool:
    # An in-place increment, so it can't overwrite seats a concurrent booking just took.
    stmt = (
        update(Event)
        .where(Event.id == event_id, Event.deleted_at.is_(None), Event.starts_at > now)
        .values(seats_available=Event.seats_available + seats)
        .execution_options(synchronize_session="fetch")
    )
    return db.execute(stmt).rowcount == 1


def give_back_seats(db: Session, event_id: int, tickets: int) -> None:
    stmt = (
        update(Event)
        .where(Event.id == event_id)
        .values(seats_available=Event.seats_available + tickets)
        .execution_options(synchronize_session="fetch")
    )
    db.execute(stmt)

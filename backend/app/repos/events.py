from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Event


def add(db: Session, event: Event) -> Event:
    db.add(event)
    db.flush()
    return event


def get(db: Session, event_id: int) -> Event | None:
    return db.get(Event, event_id)


def upcoming(db: Session, now: datetime) -> list[Event]:
    query = select(Event).where(Event.starts_at > now).order_by(Event.starts_at, Event.id)
    return list(db.scalars(query))

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Event


def add(db: Session, event: Event) -> Event:
    db.add(event)
    db.flush()
    return event


# Every read goes through this so a deleted event can't leak into any endpoint.
live = select(Event).where(Event.deleted_at.is_(None))


def get(db: Session, event_id: int) -> Event | None:
    return db.scalar(live.where(Event.id == event_id))


def upcoming(db: Session, now: datetime) -> list[Event]:
    query = live.where(Event.starts_at > now).order_by(Event.starts_at, Event.id)
    return list(db.scalars(query))

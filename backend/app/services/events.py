from datetime import datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.errors import Conflict, Invalid
from app.models import Event
from app.repos import events
from app.schemas.event import EventIn


def _commit(db: Session, code: str) -> None:
    # The unique index decides; a pre-check would still lose a race between two admins.
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict(f"Event code '{code}' is already in use", "EVENT_CODE_TAKEN") from None


def create(db: Session, data: EventIn, now: datetime) -> Event:
    if data.starts_at <= now:
        raise Invalid("starts_at", "Event must start in the future")
    try:
        event = events.add(db, Event(**data.model_dump()))
    except IntegrityError:
        db.rollback()
        raise Conflict(f"Event code '{data.code}' is already in use", "EVENT_CODE_TAKEN") from None
    _commit(db, data.code)
    return event

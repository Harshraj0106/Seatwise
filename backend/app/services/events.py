from datetime import datetime

from sqlalchemy.orm import Session

from app.errors import Invalid
from app.models import Event
from app.repos import events
from app.schemas.event import EventIn


def create(db: Session, data: EventIn, now: datetime) -> Event:
    if data.starts_at <= now:
        raise Invalid("starts_at", "Event must start in the future")
    event = events.add(db, Event(**data.model_dump()))
    db.commit()
    return event

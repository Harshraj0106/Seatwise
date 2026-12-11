from sqlalchemy.orm import Session

from app.models import Event
from app.repos import events
from app.schemas.event import EventIn


def create(db: Session, data: EventIn) -> Event:
    event = events.add(db, Event(**data.model_dump()))
    db.commit()
    return event

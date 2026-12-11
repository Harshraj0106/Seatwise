from sqlalchemy.orm import Session

from app.models import Event


def add(db: Session, event: Event) -> Event:
    db.add(event)
    db.flush()
    return event

from sqlalchemy.orm import Session

from app.models import Booking


def add(db: Session, booking: Booking) -> Booking:
    db.add(booking)
    db.flush()
    return booking

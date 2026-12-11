from sqlalchemy.orm import Session

from app.models import User


def add(db: Session, user: User) -> User:
    db.add(user)
    db.flush()
    return user

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import User


def add(db: Session, user: User) -> User:
    db.add(user)
    db.flush()
    return user


def by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email))


def by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)

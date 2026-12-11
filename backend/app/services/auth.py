from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Role, User
from app.repos import users
from app.schemas.auth import AuthOut, RegisterIn, UserOut
from app.security import hash_password, make_token


def register(db: Session, data: RegisterIn, settings: Settings) -> User:
    user = User(
        email=data.email.lower(),
        name=data.name,
        password_hash=hash_password(data.password, settings.bcrypt_rounds),
        role=Role.user,
    )
    users.add(db, user)
    db.commit()
    return user


def session_for(user: User, settings: Settings) -> AuthOut:
    token = make_token(user.id, settings.jwt_secret, settings.jwt_ttl_minutes, datetime.now(UTC))
    return AuthOut(
        access_token=token,
        expires_in=settings.jwt_ttl_minutes * 60,
        user=UserOut.model_validate(user),
    )

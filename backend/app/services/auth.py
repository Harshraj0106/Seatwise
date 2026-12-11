from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.errors import Conflict, Unauthorized
from app.models import Role, User
from app.repos import users
from app.schemas.auth import AuthOut, LoginIn, RegisterIn, UserOut
from app.security import check_password, dummy_hash, hash_password, make_token, read_token

CHALLENGE = {"WWW-Authenticate": "Bearer"}


def register(db: Session, data: RegisterIn, settings: Settings, role: Role = Role.user) -> User:
    # Only the CLI passes role=admin; the HTTP route never does.
    user = User(
        email=data.email.lower(),
        name=data.name,
        password_hash=hash_password(data.password, settings.bcrypt_rounds),
        role=role,
    )
    # The unique index is the single source of truth: checking first would still race.
    try:
        users.add(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise Conflict("An account with this email already exists", "EMAIL_TAKEN") from None
    return user


def promote(db: Session, email: str) -> bool:
    """Make an existing account an admin. False if there is no such account."""
    user = users.by_email(db, email.lower())
    if user is None:
        return False
    user.role = Role.admin
    db.commit()
    return True


def login(db: Session, data: LoginIn, settings: Settings) -> User:
    user = users.by_email(db, data.email.lower())
    hashed = user.password_hash if user else dummy_hash(settings.bcrypt_rounds)
    if not check_password(data.password, hashed) or user is None:
        raise Unauthorized("Invalid email or password", "INVALID_CREDENTIALS")
    return user


def user_for_token(db: Session, token: str, settings: Settings) -> User:
    # Re-load the user each time so a deleted or demoted account loses access immediately.
    user_id = read_token(token, settings.jwt_secret)
    user = users.by_id(db, user_id) if user_id is not None else None
    if user is None:
        raise Unauthorized("Invalid or expired token", "INVALID_TOKEN", CHALLENGE)
    return user


def session_for(user: User, settings: Settings) -> AuthOut:
    token = make_token(user.id, settings.jwt_secret, settings.jwt_ttl_minutes, datetime.now(UTC))
    return AuthOut(
        access_token=token,
        expires_in=settings.jwt_ttl_minutes * 60,
        user=UserOut.model_validate(user),
    )

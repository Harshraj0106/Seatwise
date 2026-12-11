from collections.abc import Iterator
from datetime import datetime
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import Settings
from app.errors import Forbidden, Unauthorized
from app.models import Role, User
from app.services import auth


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.sessions() as db:
        yield db


Db = Annotated[Session, Depends(get_db)]
Conf = Annotated[Settings, Depends(get_settings)]

# auto_error=False so a missing token goes through our own {detail, code} error.
_bearer = HTTPBearer(auto_error=False)


def current_user(
    db: Db, settings: Conf, creds: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]
) -> User:
    if creds is None:
        raise Unauthorized("Not authenticated", "NOT_AUTHENTICATED", auth.CHALLENGE)
    return auth.user_for_token(db, creds.credentials, settings)


CurrentUser = Annotated[User, Depends(current_user)]


def admin_user(user: CurrentUser) -> User:
    # The UI hides admin controls, but this check is the real guard.
    if user.role != Role.admin:
        raise Forbidden("Admin access required", "FORBIDDEN")
    return user


AdminUser = Annotated[User, Depends(admin_user)]


def get_now(request: Request) -> datetime:
    return request.app.state.clock()


Now = Annotated[datetime, Depends(get_now)]

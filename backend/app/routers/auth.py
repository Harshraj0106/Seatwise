from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import Settings
from app.deps import get_db, get_settings
from app.schemas.auth import AuthOut, LoginIn, RegisterIn
from app.services import auth

router = APIRouter(prefix="/api/auth", tags=["auth"])

Db = Annotated[Session, Depends(get_db)]
Conf = Annotated[Settings, Depends(get_settings)]


@router.post("/register", status_code=201, response_model=AuthOut)
def register(body: RegisterIn, db: Db, settings: Conf):
    user = auth.register(db, body, settings)
    return auth.session_for(user, settings)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, db: Db, settings: Conf):
    user = auth.login(db, body, settings)
    return auth.session_for(user, settings)

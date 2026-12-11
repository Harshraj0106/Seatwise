from fastapi import APIRouter

from app.deps import Conf, CurrentUser, Db
from app.schemas.auth import AuthOut, LoginIn, RegisterIn, UserOut
from app.services import auth

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", status_code=201, response_model=AuthOut)
def register(body: RegisterIn, db: Db, settings: Conf):
    user = auth.register(db, body, settings)
    return auth.session_for(user, settings)


@router.post("/login", response_model=AuthOut)
def login(body: LoginIn, db: Db, settings: Conf):
    user = auth.login(db, body, settings)
    return auth.session_for(user, settings)


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser):
    return user

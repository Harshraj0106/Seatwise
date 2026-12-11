from datetime import datetime, timedelta
from functools import cache

import bcrypt
import jwt

ALGO = "HS256"


def hash_password(password: str, rounds: int) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds)).decode()


def make_token(user_id: int, secret: str, ttl_minutes: int, now: datetime) -> str:
    claims = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=ttl_minutes)}
    return jwt.encode(claims, secret, algorithm=ALGO)


def check_password(password: str, hashed: str) -> bool:
    return bcrypt.checkpw(password.encode(), hashed.encode())


@cache
def dummy_hash(rounds: int) -> str:
    """A throwaway hash at the real cost, so a login for an unknown email takes as long
    as one with a wrong password and response timing can't reveal who has an account."""
    return hash_password("not-a-real-password", rounds)

from datetime import datetime, timedelta

import bcrypt
import jwt

ALGO = "HS256"


def hash_password(password: str, rounds: int) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt(rounds)).decode()


def make_token(user_id: int, secret: str, ttl_minutes: int, now: datetime) -> str:
    claims = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=ttl_minutes)}
    return jwt.encode(claims, secret, algorithm=ALGO)

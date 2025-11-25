import uuid, hashlib
from datetime import datetime, timedelta, timezone
import jwt
from app.core.config import settings

def now_utc() -> datetime:
    return datetime.now(timezone.utc)

def create_access_token(sub: str, uid: int) -> str:
    expire = now_utc() + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": sub,
        "uid": uid,
        "exp": int(expire.timestamp()),
        "iat": int(now_utc().timestamp()),
        "type": "access",
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)

def create_refresh_token(sub: str, uid: int) -> tuple[str, str, datetime]:
    expire = now_utc() + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    jti = str(uuid.uuid4())
    payload = {
        "sub": sub,
        "uid": uid,
        "exp": int(expire.timestamp()),
        "iat": int(now_utc().timestamp()),
        "jti": jti,
        "type": "refresh",
    }
    token = jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    token_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    return token, token_hash, expire

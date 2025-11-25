from datetime import datetime, timezone
from typing import Optional

import jwt, hashlib
from passlib.context import CryptContext
from passlib.exc import UnknownHashError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.core.security import create_access_token, create_refresh_token
from app.models.user import User
from app.models.user_session import UserSession

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class AuthService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def authenticate_user(self, email: str, password: str) -> Optional[User]:
        result = await self.session.execute(select(User).where(User.email_address == email))
        user = result.scalar_one_or_none()
        if not user:
            return None

        ok = False
        if user.password:
            try:
                ok = pwd_context.verify(password, user.password)
            except UnknownHashError:
                ok = (user.password == password)  # legacy plain-text fallback
        if not ok:
            return None

        # status int: treat 0 as inactive
        if user.status == 0:
            return None
        return user

    async def issue_tokens_for(self, user: User):
        sub = user.email_address or str(user.id)
        access = create_access_token(sub, user.id)
        refresh_token, token_hash, _exp = create_refresh_token(sub, user.id)

        # store hash in public.session.jwt_token (one per user; overwrite if exists)
        now = datetime.now(timezone.utc)
        existing = await self.session.execute(select(UserSession).where(UserSession.user_id == user.id))
        s = existing.scalar_one_or_none()
        if s:
            s.jwt_token = token_hash
            s.updatedAt = now
        else:
            s = UserSession(
                user_id=user.id,
                jwt_token=token_hash,
                firebase_token=None,
                createdAt=now,
                updatedAt=now,
            )
            self.session.add(s)
        await self.session.commit()
        return {"access_token": access, "refresh_token": refresh_token, "token_type": "bearer"}

    async def rotate_refresh_token(self, refresh_token: str):
        # decode without signature to get uid; then verify fully
        try:
            payload_unsafe = jwt.decode(refresh_token, options={"verify_signature": False})
        except jwt.PyJWTError:
            return None
        uid = payload_unsafe.get("uid")
        if not uid:
            return None

        token_hash = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
        result = await self.session.execute(select(UserSession).where(UserSession.user_id == uid))
        s = result.scalar_one_or_none()
        if not s or s.jwt_token != token_hash:
            return None

        # verify signature + expiry
        from app.core.config import settings
        try:
            jwt.decode(refresh_token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        except jwt.PyJWTError:
            return None

        # rotate: replace stored hash with new one
        user_row = await self.session.execute(select(User).where(User.id == uid))
        user = user_row.scalar_one_or_none()
        if not user:
            return None

        sub = user.email_address or str(user.id)
        access = create_access_token(sub, user.id)
        new_refresh, new_hash, _exp = create_refresh_token(sub, user.id)
        s.jwt_token = new_hash
        s.updatedAt = datetime.now(timezone.utc)
        await self.session.commit()
        return {"access_token": access, "refresh_token": new_refresh, "token_type": "bearer"}

    async def revoke_refresh_token(self, refresh_token: str):
        try:
            payload_unsafe = jwt.decode(refresh_token, options={"verify_signature": False})
        except jwt.PyJWTError:
            return True
        uid = payload_unsafe.get("uid")
        if not uid:
            return True

        token_hash = hashlib.sha256(refresh_token.encode("utf-8")).hexdigest()
        result = await self.session.execute(select(UserSession).where(UserSession.user_id == uid))
        s = result.scalar_one_or_none()
        if s and s.jwt_token == token_hash:
            await self.session.execute(delete(UserSession).where(UserSession.id == s.id))
            await self.session.commit()
        return True

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

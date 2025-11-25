from datetime import datetime, timezone
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import Integer, DateTime, Text, ForeignKey
from app.db.base import Base

def utcnow():
    return datetime.now(timezone.utc)

class UserSession(Base):
    __tablename__ = "session"  # maps to public.session

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # ✅ Remove "public." so it resolves to the mapped User table (__tablename__="user")
    user_id: Mapped[int] = mapped_column(
        ForeignKey("user.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    jwt_token: Mapped[str | None] = mapped_column(Text)      # store HASH(refresh_token) here
    firebase_token: Mapped[str | None] = mapped_column(Text) # leave as-is if used elsewhere
    createdAt: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updatedAt: Mapped[datetime] = mapped_column(DateTime(timezone=True))

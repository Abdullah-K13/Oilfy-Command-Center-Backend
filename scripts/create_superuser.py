import argparse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
import asyncio

from app.db.session import AsyncSessionLocal
from app.models.user import User
from app.services.auth_service import hash_password

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--name", default="Admin")
    args = parser.parse_args()

    async with AsyncSessionLocal() as session:  # type: AsyncSession
        existing = await session.execute(select(User).where(User.email == args.email))
        if existing.scalar_one_or_none():
            print("User already exists")
            return

        user = User(
            email=args.email,
            full_name=args.name,
            hashed_password=hash_password(args.password),
            is_active=True,
            is_superuser=True,
        )
        session.add(user)
        await session.commit()
        print(f"Created superuser: {args.email}")

if __name__ == "__main__":
    asyncio.run(main())

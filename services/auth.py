from core.security import create_access_token, verify_password
from models.users import User
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession


async def authenticate(db: AsyncSession, username: str, password: str) -> str | None:
    user = await db.scalar(select(User).where(User.username == username))
    if user is None or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return create_access_token(user.username)

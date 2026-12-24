from collections.abc import Awaitable, Callable

from fastapi import Depends, HTTPException, status
from models.users import User

from core.security import get_current_user


def require_roles(*role_names: str) -> Callable[..., Awaitable[User]]:
    async def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role is None or current_user.role.name not in role_names:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user

    return dependency

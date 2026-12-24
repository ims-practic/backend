from core.permissions import require_roles
from core.security import hash_password
from db.session import get_db
from fastapi import APIRouter, Depends, HTTPException, Query, status
from models.roles import Role
from models.types import EventType
from models.users import User
from schemas.users import UserCreate, UserRead, UserUpdate
from services.event_logger import log_event
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserRead])
async def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_roles("Admin")),
) -> list[User]:
    result = await db.scalars(
        select(User).order_by(User.id).offset((page - 1) * page_size).limit(page_size)
    )
    return list(result)


@router.post("", response_model=UserRead, status_code=status.HTTP_201_CREATED)
async def create_user(
    payload: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
) -> User:
    if await db.scalar(select(User).where(User.username == payload.username)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Имя пользователя уже занято"
        )
    role = await db.get(Role, payload.role_id)
    if role is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Роль не найдена")
    user = User(
        username=payload.username,
        full_name=payload.full_name,
        password_hash=hash_password(payload.password),
        role_id=role.id,
        is_active=payload.is_active,
    )
    db.add(user)
    await db.flush()
    await log_event(
        db,
        EventType.USER_CREATED,
        user_id=current_user.id,
        details={"created_user_id": user.id},
    )
    await db.commit()
    await db.refresh(user)
    return user


@router.patch("/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int,
    payload: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_roles("Admin")),
) -> User:
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Пользователь не найден")
    values = payload.model_dump(exclude_unset=True)
    password = values.pop("password", None)
    if password is not None:
        user.password_hash = hash_password(password)
    if "role_id" in values and await db.get(Role, values["role_id"]) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Роль не найдена")
    for field, value in values.items():
        setattr(user, field, value)
    await log_event(
        db,
        EventType.USER_UPDATED,
        user_id=current_user.id,
        details={"updated_user_id": user.id},
    )
    await db.commit()
    await db.refresh(user)
    return user

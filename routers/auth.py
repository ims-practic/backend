from core.security import get_current_user
from db.session import get_db
from fastapi import APIRouter, Depends, HTTPException, status
from models.users import User
from schemas.auth import LoginRequest, TokenResponse
from schemas.users import UserRead
from services.auth import authenticate
from sqlalchemy.ext.asyncio import AsyncSession

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
async def login(payload: LoginRequest, db: AsyncSession = Depends(get_db)) -> TokenResponse:
    token = await authenticate(db, payload.username, payload.password)
    if token is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Неверные учётные данные или учётная запись неактивна",
        )
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserRead)
async def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user

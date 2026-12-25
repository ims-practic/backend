from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from core.config import get_settings
from core.security import hash_password
from db.session import SessionLocal, engine
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from models import Base
from models.roles import Role
from models.users import User
from routers import alerts, auth, dashboard, equipment, events, sensors, telemetry, users, websocket
from services.demo_mode import reset_stale_sessions, seed_demo_data, start_demo_emulation
from sqlalchemy import select


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with SessionLocal() as db:
        role_names = {
            "Operator": 1,
            "Engineer": 2,
            "Admin": 3,
        }
        for name, code in role_names.items():
            if await db.scalar(select(Role).where(Role.name == name)) is None:
                db.add(Role(code=code, name=name, description=f"{name} role"))
        await db.commit()

        admin = await db.scalar(select(User).where(User.username == settings.admin_username))
        if admin is None:
            admin_role = await db.scalar(select(Role).where(Role.name == "Admin"))
            if admin_role is not None:
                db.add(
                    User(
                        username=settings.admin_username,
                        full_name="System Administrator",
                        password_hash=hash_password(settings.admin_password),
                        role_id=admin_role.id,
                        is_active=True,
                    )
                )
                await db.commit()

        # Задачи эмуляции живут в памяти процесса: после перезапуска сессии висят в RUNNING.
        await reset_stale_sessions(db)

        if settings.demo:
            await seed_demo_data(db)
            await start_demo_emulation(db)
    yield
    await engine.dispose()


settings = get_settings()
app = FastAPI(title=settings.app_name, lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(equipment.router)
app.include_router(sensors.router)
app.include_router(telemetry.router)
app.include_router(alerts.router)
app.include_router(events.router)
app.include_router(dashboard.router)
app.include_router(websocket.router)


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    """Проверка доступности сервиса."""
    return {"status": "ok"}

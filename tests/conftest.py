"""Фикстуры тестов: in-memory SQLite, клиент приложения, роли и пользователи.

Переменные окружения задаются до импорта модулей backend:
core.config требует DATABASE_URL, JWT_SECRET и ADMIN_PASSWORD без значений по умолчанию.
"""

import os
import sys

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

os.environ["DATABASE_URL"] = "sqlite+aiosqlite://"
os.environ["JWT_SECRET"] = "test-jwt-secret-not-for-production"
os.environ["ADMIN_USERNAME"] = "admin"
os.environ["ADMIN_PASSWORD"] = "test-admin-password"

import httpx  # noqa: E402
import pytest  # noqa: E402
import pytest_asyncio  # noqa: E402
from core.security import hash_password  # noqa: E402
from db.session import get_db  # noqa: E402
from main import app  # noqa: E402
from models import Base  # noqa: E402
from models.roles import Role  # noqa: E402
from models.users import User  # noqa: E402
from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import StaticPool  # noqa: E402

TEST_PASSWORD = "TestPass123"


@pytest_asyncio.fixture(autouse=True)
async def seeded(session_factory):
    """Роли и пользователи для RBAC: operator, engineer, admin."""
    async with session_factory() as db:
        roles: dict[str, Role] = {}
        for code, name in ((1, "Operator"), (2, "Engineer"), (3, "Admin")):
            role = Role(code=code, name=name, description=f"Роль {name}")
            db.add(role)
            await db.flush()
            roles[name] = role
        users: dict[str, User] = {}
        for username in ("operator", "engineer", "admin"):
            user = User(
                username=username,
                full_name=f"Тестовый пользователь {username}",
                password_hash=hash_password(TEST_PASSWORD),
                role_id=roles[username.capitalize()].id,
                is_active=True,
            )
            db.add(user)
            users[username] = user
        await db.commit()
    return users


@pytest_asyncio.fixture
async def engine():
    """In-memory SQLite: StaticPool даёт всем сессиям одно общее соединение."""
    test_engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with test_engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield test_engine
    await test_engine.dispose()


@pytest_asyncio.fixture
async def session_factory(engine):
    """Фабрика сессий тестовой базы."""
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


@pytest_asyncio.fixture
async def client(session_factory):
    """HTTP-клиент приложения, зависимость get_db подменена тестовой базой."""

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest_asyncio.fixture
async def auth_headers(client):
    """Заголовки Authorization для всех тестовых пользователей."""
    headers = {}
    for username in ("operator", "engineer", "admin"):
        response = await client.post(
            "/api/auth/login", json={"username": username, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200
        token = response.json()["access_token"]
        headers[username] = {"Authorization": f"Bearer {token}"}
    return headers


@pytest.fixture
def test_password() -> str:
    """Пароль тестовых пользователей."""
    return TEST_PASSWORD

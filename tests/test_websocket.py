"""WebSocket-аутентификация: токен в Sec-WebSocket-Protocol вместо query-параметра."""

import pytest
import pytest_asyncio
import routers.websocket as ws_router
from core.config import get_settings
from jose import jwt
from main import app
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect


def _token(username: str) -> str:
    """JWT: sub = имя пользователя, подпись тестовым секретом из conftest."""
    settings = get_settings()
    return jwt.encode({"sub": username}, settings.jwt_secret, algorithm=settings.jwt_algorithm)


@pytest_asyncio.fixture
async def ws_client(session_factory, monkeypatch):
    """TestClient; SessionLocal эндпоинта подменён тестовой базой (эндпоинт читает users напрямую)."""
    monkeypatch.setattr(ws_router, "SessionLocal", session_factory)
    return TestClient(app)


def test_ws_connects_with_valid_token(ws_client):
    """Действительный токен в подпротоколах — соединение установлено."""
    with ws_client.websocket_connect(
        "/ws/telemetry", subprotocols=["bearer", _token("operator")]
    ) as ws:
        ws.send_text("ping")


def test_ws_rejects_invalid_token(ws_client):
    """Неверный токен — соединение закрывается кодом 1008."""
    with (
        pytest.raises(WebSocketDisconnect) as exc_info,
        ws_client.websocket_connect("/ws/telemetry", subprotocols=["bearer", "garbage.token"]),
    ):
        pass
    assert exc_info.value.code == 1008


def test_ws_rejects_missing_token(ws_client):
    """Без подпротоколов соединение не принимается."""
    with (
        pytest.raises(WebSocketDisconnect) as exc_info,
        ws_client.websocket_connect("/ws/telemetry"),
    ):
        pass
    assert exc_info.value.code == 1008

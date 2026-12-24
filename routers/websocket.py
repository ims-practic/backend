from core.config import get_settings
from db.session import SessionLocal
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
from models.users import User
from sqlalchemy import select
from websocket.manager import connection_manager

router = APIRouter()


@router.websocket("/ws/telemetry")
async def telemetry_websocket(websocket: WebSocket) -> None:
    # Токен передаётся в Sec-WebSocket-Protocol (подпротоколы "bearer", <token>),
    # вместо query-параметра: query-параметры попадают в логи прокси и сервера.
    subprotocols = websocket.scope.get("subprotocols") or []
    token = subprotocols[1] if len(subprotocols) == 2 and subprotocols[0] == "bearer" else None
    if token is None:
        await websocket.close(code=1008)
        return
    try:
        payload = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=[get_settings().jwt_algorithm],
        )
        username = payload.get("sub")
    except JWTError:
        await websocket.close(code=1008)
        return
    if not username:
        await websocket.close(code=1008)
        return

    async with SessionLocal() as db:
        user = await db.scalar(select(User).where(User.username == str(username)))
    if user is None or not user.is_active:
        await websocket.close(code=1008)
        return

    await connection_manager.connect(websocket, user.id)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        connection_manager.disconnect(websocket, user.id)

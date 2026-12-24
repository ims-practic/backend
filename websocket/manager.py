from dataclasses import dataclass

from fastapi import WebSocket


@dataclass(frozen=True)  # frozen: Connection кладётся в set, нужен __hash__
class Connection:
    websocket: WebSocket
    user_id: int


class ConnectionManager:
    def __init__(self) -> None:
        self.active: dict[int, set[Connection]] = {}

    async def connect(self, websocket: WebSocket, user_id: int) -> None:
        # Эхо подпротокола "bearer" обязательно: клиент прислал Sec-WebSocket-Protocol,
        # Chrome рвёт handshake, если сервер не вернул выбранный подпротокол в 101.
        await websocket.accept(subprotocol="bearer")
        self.active.setdefault(user_id, set()).add(Connection(websocket, user_id))

    def disconnect(self, websocket: WebSocket, user_id: int) -> None:
        connections = self.active.get(user_id)
        if connections is not None:
            connections = {item for item in connections if item.websocket is not websocket}
            if connections:
                self.active[user_id] = connections
            else:
                self.active.pop(user_id, None)

    async def broadcast(self, message: dict[str, object]) -> None:
        stale: list[tuple[int, Connection]] = []
        for user_id, connections in list(self.active.items()):
            for connection in list(connections):
                try:
                    await connection.websocket.send_json(message)
                except RuntimeError:
                    stale.append((user_id, connection))
        for user_id, connection in stale:
            self.disconnect(connection.websocket, user_id)


connection_manager = ConnectionManager()

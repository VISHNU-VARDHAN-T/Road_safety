from collections import defaultdict
from datetime import datetime, timezone
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self) -> None:
        self.dispatcher_connections: set[WebSocket] = set()
        self.ambulance_connections: dict[str, set[WebSocket]] = defaultdict(set)
        self.police_connections: dict[str, set[WebSocket]] = defaultdict(set)

    async def connect_dispatcher(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.dispatcher_connections.add(websocket)

    def disconnect_dispatcher(self, websocket: WebSocket) -> None:
        self.dispatcher_connections.discard(websocket)

    async def connect_ambulance(self, ambulance_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.ambulance_connections[ambulance_id].add(websocket)

    def disconnect_ambulance(self, ambulance_id: str, websocket: WebSocket) -> None:
        self.ambulance_connections[ambulance_id].discard(websocket)

    async def connect_police(self, officer_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.police_connections[officer_id].add(websocket)

    def disconnect_police(self, officer_id: str, websocket: WebSocket) -> None:
        self.police_connections[officer_id].discard(websocket)

    async def _send_to_set(self, connections: set[WebSocket], message: dict) -> list[WebSocket]:
        dead: list[WebSocket] = []
        for ws in list(connections):
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        return dead

    async def emit(
        self,
        event_type: str,
        payload: dict,
        *,
        ambulance_ids: list[str] | None = None,
        officer_ids: list[str] | None = None,
        include_dispatcher: bool = True,
    ) -> None:
        envelope = {
            "event": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": payload,
        }

        if include_dispatcher:
            dead = await self._send_to_set(self.dispatcher_connections, envelope)
            for ws in dead:
                self.dispatcher_connections.discard(ws)

        for amb_id in ambulance_ids or []:
            conns = self.ambulance_connections.get(amb_id)
            if conns:
                dead = await self._send_to_set(conns, envelope)
                for ws in dead:
                    conns.discard(ws)

        for off_id in officer_ids or []:
            conns = self.police_connections.get(off_id)
            if conns:
                dead = await self._send_to_set(conns, envelope)
                for ws in dead:
                    conns.discard(ws)


ws_manager = ConnectionManager()

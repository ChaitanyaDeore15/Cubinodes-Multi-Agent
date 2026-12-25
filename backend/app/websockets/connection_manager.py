import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Room-based WebSocket manager for real-time task & tenant event streaming."""

    def __init__(self) -> None:
        self._rooms: Dict[str, List[WebSocket]] = {}

    async def connect(self, room: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self._rooms.setdefault(room, []).append(websocket)

    def disconnect(self, room: str, websocket: WebSocket) -> None:
        conns = self._rooms.get(room)
        if not conns:
            return
        if websocket in conns:
            conns.remove(websocket)
        if not conns:
            self._rooms.pop(room, None)

    async def broadcast(self, room: str, event_type: str, payload: Dict[str, Any]) -> None:
        conns = list(self._rooms.get(room, []))
        if not conns:
            return
        message = json.dumps(
            {
                "type": event_type,
                "payload": payload,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            },
            default=str,
        )
        dead: List[WebSocket] = []
        for ws in conns:
            try:
                await ws.send_text(message)
            except Exception as exc:
                logger.debug("WebSocket send failed (%s); pruning connection.", exc)
                dead.append(ws)
        for ws in dead:
            self.disconnect(room, ws)

    async def emit_task_event(self, tenant_id: str, task_id: str, event_type: str, payload: Dict[str, Any]) -> None:
        enriched = {"task_id": task_id, **payload}
        await self.broadcast(f"task:{tenant_id}:{task_id}", event_type, enriched)
        await self.broadcast(f"tenant:{tenant_id}", event_type, enriched)


ws_manager = ConnectionManager()

"""
WebSocket Connection Manager (`backend/app/services/ws_manager.py`).

Broadcasts live predictions, session updates, and security alerts to connected
Admin Security Dashboard clients in real time.
"""

import json
from typing import Any, Dict, List
from fastapi import WebSocket


class WebSocketHub:
    def __init__(self):
        self.admin_connections: List[WebSocket] = []

    async def connect_admin(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.admin_connections.append(websocket)

    def disconnect_admin(self, websocket: WebSocket) -> None:
        if websocket in self.admin_connections:
            self.admin_connections.remove(websocket)

    async def broadcast_admin(self, message: Dict[str, Any]) -> None:
        if not self.admin_connections:
            return
        payload = json.dumps(message, default=str)
        dead: List[WebSocket] = []
        for ws in list(self.admin_connections):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect_admin(ws)


ws_hub = WebSocketHub()

from fastapi import WebSocket
from typing import Dict, List
import structlog
from uuid import UUID

logger = structlog.get_logger()

class ConnectionManager:
    """
    Manages active WebSocket connections to stream logs and agent status
    directly to the frontend dashboard.
    """
    def __init__(self):
        # Maps a session UUID to a list of active websocket connections
        self.active_connections: Dict[UUID, List[WebSocket]] = {}

    async def connect(self, session_id: UUID, websocket: WebSocket):
        await websocket.accept()
        if session_id not in self.active_connections:
            self.active_connections[session_id] = []
        self.active_connections[session_id].append(websocket)
        logger.info("websocket.connected", session_id=str(session_id))

    def disconnect(self, session_id: UUID, websocket: WebSocket):
        if session_id in self.active_connections:
            self.active_connections[session_id].remove(websocket)
            if not self.active_connections[session_id]:
                del self.active_connections[session_id]
            logger.info("websocket.disconnected", session_id=str(session_id))

    async def broadcast(self, session_id: UUID, message: dict):
        """
        Sends a JSON payload to all connected clients for a specific session.
        """
        if session_id in self.active_connections:
            for connection in self.active_connections[session_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.warning("websocket.send_failed", error=str(e))
                    self.disconnect(session_id, connection)

manager = ConnectionManager()

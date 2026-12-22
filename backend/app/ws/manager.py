from collections import defaultdict
import logging
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages active WebSocket connections grouped by team_id."""

    def __init__(self):
        self.active_connections: dict[int, set[WebSocket]] = defaultdict(set)

    async def connect(self, team_id: int, websocket: WebSocket):
        """Accept a validated WebSocket connection and register it under team_id."""
        await websocket.accept()
        self.active_connections[team_id].add(websocket)

    def disconnect(self, team_id: int, websocket: WebSocket):
        """Remove a WebSocket connection from team_id and prune empty sets."""
        connections = self.active_connections.get(team_id)
        if not connections:
            return
        connections.discard(websocket)
        if not connections:
            self.active_connections.pop(team_id, None)

    async def broadcast(self, team_id: int, message: dict):
        """Broadcast a JSON event to all connected clients in a team.

        Dead or failing sockets are disconnected cleanly without interrupting
        the remaining clients or the triggering HTTP request.
        """
        connections = list(self.active_connections.get(team_id, ()))
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception as exc:
                logger.warning(
                    "WebSocket send failed for team_id=%s (%s); disconnecting socket.",
                    team_id,
                    type(exc).__name__,
                )
                self.disconnect(team_id, ws)


manager = ConnectionManager()

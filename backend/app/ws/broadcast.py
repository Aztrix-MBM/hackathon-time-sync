import logging

from app.ws.manager import manager

logger = logging.getLogger(__name__)


async def safe_broadcast(team_id: int, event_type: str):
    """Broadcast a WebSocket event to a team without failing the triggering HTTP response."""
    try:
        await manager.broadcast(
            team_id,
            {"type": event_type, "team_id": team_id},
        )
    except Exception as exc:
        logger.warning(
            "WebSocket broadcast failed for team_id=%s event=%s (%s)",
            team_id,
            event_type,
            type(exc).__name__,
        )

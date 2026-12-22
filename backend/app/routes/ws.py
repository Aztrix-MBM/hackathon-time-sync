from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.team import TeamMember
from app.security import decode_access_token
from app.ws.manager import manager

router = APIRouter(tags=["websocket"])


@router.websocket("/ws/team/{team_id}")
async def team_websocket(
    websocket: WebSocket,
    team_id: int,
    token: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    """WebSocket endpoint for real-time team updates.

    Security:
    - Authenticates JWT passed via `?token=` query param before accepting.
    - Verifies team membership once on connect; closes with 1008 on failure.
    - Never logs the token value.
    """
    if not token:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    user_id = decode_access_token(token)
    if user_id is None:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    is_member = (
        db.query(TeamMember)
        .filter(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
        .first()
    )
    if not is_member:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await manager.connect(team_id, websocket)
    try:
        while True:
            # Keep connection alive and drain any client ping/heartbeat messages
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(team_id, websocket)
    except Exception:
        manager.disconnect(team_id, websocket)

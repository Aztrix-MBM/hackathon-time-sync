import logging
import os
import re
import time
from fastapi import APIRouter, Depends, HTTPException, status
import httpx
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.alert import TeamAlertConfig
from app.models.availability import Availability
from app.models.user import User
from app.routes.availability import _calculate_overlap, _require_team_member
from app.schemas.alert import AlertConfigResponse, AlertConfigUpdate
from app.security import get_current_user
from app.ws.manager import manager

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/teams/{team_id}/alerts", tags=["alerts"])

ALERT_THROTTLE_SECONDS = 600
_last_sent_at: dict[tuple[int, str], float] = {}


def _sanitize_ntfy_topic(raw: str) -> str:
    """Allow safe ntfy topic characters only."""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,120}", cleaned):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Topic must be 3-120 characters (letters, numbers, '-' or '_')",
        )
    return cleaned


async def send_ntfy_push(topic: str, title: str, message: str):
    """Send a push notification to the creator's phone via ntfy.sh."""
    if not topic:
        return
    async with httpx.AsyncClient(timeout=5.0) as client:
        resp = await client.post(
            f"https://ntfy.sh/{topic}",
            content=message.encode("utf-8"),
            headers={"Title": title, "Tags": "fire,rocket"},
        )
        resp.raise_for_status()


async def notify_creator_if_all_free(team_id: int, db: Session):
    """Notify ONLY the team creator when an All Free overlap window exists.

    Failures in external push delivery never interrupt the triggering API request.
    """
    try:
        config = db.query(TeamAlertConfig).filter(TeamAlertConfig.team_id == team_id).first()
        if not config:
            return

        team = config.team
        member_map = {m.user.id: m.user.name for m in team.members}
        slots = db.query(Availability).filter(Availability.team_id == team_id).all()
        overlaps = _calculate_overlap(slots, member_map)
        all_free_slots = [s for s in overlaps if s.all_free]
        if not all_free_slots:
            return

        signature = ",".join(
            f"{s.date.isoformat()}|{s.start_time.strftime('%H:%M')}-{s.end_time.strftime('%H:%M')}"
            for s in all_free_slots
        )
        if signature == config.last_notified_signature:
            return

        now = time.monotonic()
        throttle_key = (team_id, signature)
        last_ts = _last_sent_at.get(throttle_key)
        if last_ts is not None and (now - last_ts) < ALERT_THROTTLE_SECONDS:
            return

        first = all_free_slots[0]
        message = (
            f"Everyone in {team.name} is free on {first.date.isoformat()} "
            f"({first.start_time.strftime('%H:%M')} - {first.end_time.strftime('%H:%M')} IST) - Let's crack it!"
        )
        config.last_notified_signature = signature
        _last_sent_at[throttle_key] = now
        db.commit()

        # Broadcast in-app alert targeted to creator_id
        try:
            await manager.broadcast(
                team_id,
                {
                    "type": "all_free_alert",
                    "team_id": team_id,
                    "creator_id": config.creator_id,
                    "message": message,
                },
            )
        except Exception:
            pass

        topic = config.ntfy_topic or os.getenv("NTFY_TOPIC", "").strip()
        if topic:
            await send_ntfy_push(
                topic,
                f"{team.name}: Everyone is Free!",
                message,
            )
    except Exception as exc:
        logger.warning(
            "Creator All-Free alert failed for team_id=%s (%s)",
            team_id,
            type(exc).__name__,
        )


@router.get("", response_model=AlertConfigResponse)
def get_alert_config(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return whether current user is the team creator and their ntfy topic."""
    _require_team_member(team_id, current_user.id, db)
    config = db.query(TeamAlertConfig).filter(TeamAlertConfig.team_id == team_id).first()
    if not config or config.creator_id != current_user.id:
        return AlertConfigResponse(is_creator=False, ntfy_topic="")
    return AlertConfigResponse(is_creator=True, ntfy_topic=config.ntfy_topic)


@router.put("", response_model=AlertConfigResponse)
def update_alert_config(
    team_id: int,
    payload: AlertConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update ntfy phone alert topic (team creator only)."""
    _require_team_member(team_id, current_user.id, db)
    config = db.query(TeamAlertConfig).filter(TeamAlertConfig.team_id == team_id).first()
    if not config or config.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team creator can configure phone alerts",
        )

    config.ntfy_topic = _sanitize_ntfy_topic(payload.ntfy_topic)
    db.commit()
    db.refresh(config)
    return AlertConfigResponse(is_creator=True, ntfy_topic=config.ntfy_topic)


@router.post("/test", status_code=status.HTTP_200_OK)
async def send_test_alert(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Send a test push notification to the team creator's phone."""
    team = _require_team_member(team_id, current_user.id, db)
    config = db.query(TeamAlertConfig).filter(TeamAlertConfig.team_id == team_id).first()
    if not config or config.creator_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the team creator can test phone alerts",
        )
    if not config.ntfy_topic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please save an ntfy topic first",
        )

    try:
        await send_ntfy_push(
            config.ntfy_topic,
            f"{team.name}: Test Alert",
            f"Phone alerts are active for {team.name}! You will be notified when everyone is free.",
        )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach ntfy.sh to send test notification",
        )
    return {"status": "sent"}

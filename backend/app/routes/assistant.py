import json
import os
import re
from fastapi import APIRouter, Depends, status
import httpx
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.availability import Availability
from app.models.task import Task
from app.models.user import User
from app.routes.availability import _calculate_overlap, _require_team_member
from app.schemas.assistant import (
    MeetingSuggestion,
    TaskBreakdownRequest,
    TaskBreakdownResponse,
)
from app.security import get_current_user
from app.ws.broadcast import safe_broadcast

router = APIRouter(prefix="/teams/{team_id}", tags=["assistant"])


def _duration_minutes(start_time, end_time) -> int:
    start_mins = start_time.hour * 60 + start_time.minute
    end_mins = end_time.hour * 60 + end_time.minute
    return max(0, end_mins - start_mins)


def _fallback_task_titles(goal: str) -> list[str]:
    """Generate structured hackathon tasks deterministically when no LLM key is configured."""
    lower = goal.lower()
    titles = [f"Define MVP scope & API contract for: {goal[:60].strip()}"]

    if any(k in lower for k in ("auth", "login", "user", "signup", "account")):
        titles.append("Implement user signup/login & JWT authentication")
    if any(k in lower for k in ("db", "database", "data", "crud", "api", "backend")):
        titles.append("Design database models & core CRUD endpoints")
    else:
        titles.append("Build backend REST endpoints & data validation")

    if any(k in lower for k in ("realtime", "real-time", "ws", "websocket", "live", "sync")):
        titles.append("Wire WebSocket live updates & auto-reconnect")

    titles.append("Build responsive React UI pages & error/loading states")
    titles.append("Test end-to-end flows, deploy & prepare 2-min demo")
    return titles[:6]


async def _generate_tasks_with_gemini(goal: str) -> list[str] | None:
    """Optionally call Gemini API if GEMINI_API_KEY is configured; return None on fallback."""
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        return None

    prompt = (
        "Break this hackathon project goal into 5 concise, actionable task titles "
        "(max 8 words each). Return ONLY a JSON array of strings.\n\n"
        f"Goal: {goal}"
    )
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-2.0-flash:generateContent?key={api_key}"
    )
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            resp = await client.post(
                url,
                json={"contents": [{"parts": [{"text": prompt}]}]},
            )
        if resp.status_code != 200:
            return None
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        match = re.search(r"\[[\s\S]*\]", text)
        if not match:
            return None
        parsed = json.loads(match.group(0))
        cleaned = [str(item).strip() for item in parsed if str(item).strip()]
        return cleaned[:6] if cleaned else None
    except Exception:
        return None


@router.get("/suggestions/meetings", response_model=list[MeetingSuggestion])
def suggest_meeting_times(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return top 3 optimal meeting windows ranked by all_free, member count, and duration."""
    team = _require_team_member(team_id, current_user.id, db)
    member_map = {m.user.id: m.user.name for m in team.members}
    total_members = len(member_map)

    slots = db.query(Availability).filter(Availability.team_id == team_id).all()
    overlaps = _calculate_overlap(slots, member_map)

    ranked = sorted(
        overlaps,
        key=lambda seg: (
            not seg.all_free,
            -len(seg.free_member_ids),
            -_duration_minutes(seg.start_time, seg.end_time),
            seg.date,
            seg.start_time,
        ),
    )[:3]

    suggestions: list[MeetingSuggestion] = []
    for seg in ranked:
        mins = _duration_minutes(seg.start_time, seg.end_time)
        if seg.all_free:
            reason = f"All {total_members} members free for {mins} mins"
        else:
            reason = f"{len(seg.free_member_ids)} / {total_members} members free for {mins} mins"
        suggestions.append(
            MeetingSuggestion(
                date=seg.date.isoformat(),
                start_time=seg.start_time.strftime("%H:%M"),
                end_time=seg.end_time.strftime("%H:%M"),
                duration_minutes=mins,
                free_member_names=seg.free_member_names,
                all_free=seg.all_free,
                reason=reason,
            )
        )
    return suggestions


@router.post("/tasks/breakdown", response_model=TaskBreakdownResponse, status_code=status.HTTP_200_OK)
async def generate_task_breakdown(
    team_id: int,
    payload: TaskBreakdownRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Generate actionable tasks from a hackathon goal and optionally add them to the board."""
    _require_team_member(team_id, current_user.id, db)

    ai_titles = await _generate_tasks_with_gemini(payload.goal)
    if ai_titles:
        titles = ai_titles
        source = "gemini"
    else:
        titles = _fallback_task_titles(payload.goal)
        source = "smart-template"

    created_count = 0
    if payload.create_tasks and titles:
        for title in titles:
            db.add(Task(team_id=team_id, title=title[:200], status="todo"))
            created_count += 1
        db.commit()
        await safe_broadcast(team_id, "task_updated")

    return TaskBreakdownResponse(
        source=source,
        titles=titles,
        created_count=created_count,
    )

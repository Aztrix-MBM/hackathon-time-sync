from collections import defaultdict
from datetime import date as date_type, time as time_type, timedelta
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.availability import Availability
from app.models.team import Team, TeamMember
from app.models.user import User
from app.schemas.availability import (
    AvailabilityCreate,
    AvailabilityRepeatCreate,
    AvailabilityResponse,
    AvailabilityUpdate,
    OverlapSlot,
)
from app.security import get_current_user
from app.ws.broadcast import safe_broadcast

router = APIRouter(prefix="/teams/{team_id}", tags=["availability"])


def _require_team_member(team_id: int, user_id: int, db: Session) -> Team:
    """Verify the team exists and the current user is a member; raise 404 or 403 otherwise."""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    is_member = (
        db.query(TeamMember)
        .filter(TeamMember.team_id == team_id, TeamMember.user_id == user_id)
        .first()
    )
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team",
        )
    return team


def _serialize_slot(slot: Availability) -> AvailabilityResponse:
    """Convert an Availability ORM row to AvailabilityResponse."""
    return AvailabilityResponse(
        id=slot.id,
        user_id=slot.user_id,
        user_name=slot.user.name,
        team_id=slot.team_id,
        date=slot.date,
        start_time=slot.start_time,
        end_time=slot.end_time,
    )


def _merge_user_intervals(intervals: list[tuple[time_type, time_type]]) -> list[tuple[time_type, time_type]]:
    """Merge overlapping or adjacent time intervals for a single user on one date."""
    if not intervals:
        return []
    sorted_intervals = sorted(intervals, key=lambda pair: (pair[0], pair[1]))
    merged = [sorted_intervals[0]]
    for start, end in sorted_intervals[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def _calculate_overlap(
    slots: list[Availability],
    member_map: dict[int, str],
) -> list[OverlapSlot]:
    """Compute team availability overlap per date using a sweep-line over boundary times.

    For each date:
    1. Merge each member's intervals so duplicate/adjacent slots do not double-count.
    2. Collect all distinct start/end boundary times and sort them.
    3. For each elementary interval [t_i, t_{i+1}), determine which team members are free.
    4. Mark all_free=True only when every member in member_map covers the interval.
    5. Merge consecutive elementary intervals that have the exact same set of free members.
    """
    total_members = len(member_map)
    if total_members == 0 or not slots:
        return []

    by_date: dict[date_type, dict[int, list[tuple[time_type, time_type]]]] = defaultdict(
        lambda: defaultdict(list)
    )
    for slot in slots:
        if slot.user_id in member_map:
            by_date[slot.date][slot.user_id].append((slot.start_time, slot.end_time))

    results: list[OverlapSlot] = []
    for day in sorted(by_date.keys()):
        user_intervals = {
            uid: _merge_user_intervals(raw)
            for uid, raw in by_date[day].items()
        }

        boundaries = sorted(
            {
                t
                for intervals in user_intervals.values()
                for start, end in intervals
                for t in (start, end)
            }
        )
        if len(boundaries) < 2:
            continue

        elementary: list[tuple[time_type, time_type, tuple[int, ...]]] = []
        for i in range(len(boundaries) - 1):
            seg_start, seg_end = boundaries[i], boundaries[i + 1]
            free_ids = tuple(
                sorted(
                    uid
                    for uid, intervals in user_intervals.items()
                    if any(s <= seg_start and seg_end <= e for s, e in intervals)
                )
            )
            if free_ids:
                elementary.append((seg_start, seg_end, free_ids))

        # Coalesce adjacent elementary segments that share the exact same free members
        coalesced: list[tuple[time_type, time_type, tuple[int, ...]]] = []
        for seg_start, seg_end, free_ids in elementary:
            if coalesced and coalesced[-1][2] == free_ids and coalesced[-1][1] == seg_start:
                prev_start, _, _ = coalesced[-1]
                coalesced[-1] = (prev_start, seg_end, free_ids)
            else:
                coalesced.append((seg_start, seg_end, free_ids))

        for seg_start, seg_end, free_ids in coalesced:
            results.append(
                OverlapSlot(
                    date=day,
                    start_time=seg_start,
                    end_time=seg_end,
                    free_member_ids=list(free_ids),
                    free_member_names=[member_map[uid] for uid in free_ids],
                    all_free=(len(free_ids) == total_members),
                )
            )

    return results


@router.get("/availability", response_model=list[AvailabilityResponse])
def list_availability(
    team_id: int,
    date: date_type | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List availability slots for a team, optionally filtered by date."""
    _require_team_member(team_id, current_user.id, db)

    query = db.query(Availability).filter(Availability.team_id == team_id)
    if date is not None:
        query = query.filter(Availability.date == date)

    slots = query.order_by(Availability.date, Availability.start_time).all()
    return [_serialize_slot(slot) for slot in slots]


@router.post("/availability", response_model=AvailabilityResponse, status_code=status.HTTP_201_CREATED)
async def create_availability(
    team_id: int,
    payload: AvailabilityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a same-day availability slot for the authenticated team member."""
    _require_team_member(team_id, current_user.id, db)

    slot = Availability(
        user_id=current_user.id,
        team_id=team_id,
        date=payload.date,
        start_time=payload.start_time,
        end_time=payload.end_time,
    )
    db.add(slot)
    db.commit()
    db.refresh(slot)

    await safe_broadcast(team_id, "availability_updated")
    from app.routes.alerts import notify_creator_if_all_free
    await notify_creator_if_all_free(team_id, db)
    return _serialize_slot(slot)


@router.post("/availability/repeat", response_model=list[AvailabilityResponse], status_code=status.HTTP_201_CREATED)
async def repeat_availability(
    team_id: int,
    payload: AvailabilityRepeatCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create the same free time slot across multiple consecutive days (skipping duplicates)."""
    _require_team_member(team_id, current_user.id, db)

    target_dates = []
    for offset in range(payload.days):
        day = payload.start_date + timedelta(days=offset)
        # weekday() >= 5 corresponds to Saturday (5) and Sunday (6)
        if payload.weekdays_only and day.weekday() >= 5:
            continue
        target_dates.append(day)

    existing_dates = {
        row.date
        for row in db.query(Availability.date)
        .filter(
            Availability.team_id == team_id,
            Availability.user_id == current_user.id,
            Availability.date.in_(target_dates),
            Availability.start_time == payload.start_time,
            Availability.end_time == payload.end_time,
        )
        .all()
    } if target_dates else set()

    created_slots: list[Availability] = []
    for day in target_dates:
        if day in existing_dates:
            continue
        slot = Availability(
            user_id=current_user.id,
            team_id=team_id,
            date=day,
            start_time=payload.start_time,
            end_time=payload.end_time,
        )
        db.add(slot)
        created_slots.append(slot)

    if created_slots:
        db.commit()
        for slot in created_slots:
            db.refresh(slot)
        await safe_broadcast(team_id, "availability_updated")
        from app.routes.alerts import notify_creator_if_all_free
        await notify_creator_if_all_free(team_id, db)

    return [_serialize_slot(slot) for slot in created_slots]


@router.put("/availability/{slot_id}", response_model=AvailabilityResponse)
async def update_availability(
    team_id: int,
    slot_id: int,
    payload: AvailabilityUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an availability slot owned by the authenticated team member."""
    _require_team_member(team_id, current_user.id, db)

    slot = (
        db.query(Availability)
        .filter(Availability.id == slot_id, Availability.team_id == team_id)
        .first()
    )
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability slot not found",
        )

    if slot.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only modify your own availability",
        )

    new_date = payload.date if payload.date is not None else slot.date
    new_start = payload.start_time if payload.start_time is not None else slot.start_time
    new_end = payload.end_time if payload.end_time is not None else slot.end_time

    if new_end <= new_start:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="end_time must be after start_time (same-day slots only)",
        )

    slot.date = new_date
    slot.start_time = new_start
    slot.end_time = new_end
    db.commit()
    db.refresh(slot)

    await safe_broadcast(team_id, "availability_updated")
    from app.routes.alerts import notify_creator_if_all_free
    await notify_creator_if_all_free(team_id, db)
    return _serialize_slot(slot)


@router.delete("/availability/{slot_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_availability(
    team_id: int,
    slot_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an availability slot owned by the authenticated team member."""
    _require_team_member(team_id, current_user.id, db)

    slot = (
        db.query(Availability)
        .filter(Availability.id == slot_id, Availability.team_id == team_id)
        .first()
    )
    if not slot:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Availability slot not found",
        )

    if slot.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own availability",
        )

    db.delete(slot)
    db.commit()
    await safe_broadcast(team_id, "availability_updated")


@router.get("/overlap", response_model=list[OverlapSlot])
def get_team_overlap(
    team_id: int,
    date: date_type | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Calculate and return overlapping free time slots for the team."""
    team = _require_team_member(team_id, current_user.id, db)
    member_map = {m.user.id: m.user.name for m in team.members}

    query = db.query(Availability).filter(Availability.team_id == team_id)
    if date is not None:
        query = query.filter(Availability.date == date)

    slots = query.all()
    return _calculate_overlap(slots, member_map)

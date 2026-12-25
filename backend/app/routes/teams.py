from datetime import timezone
import secrets
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.alert import TeamAlertConfig
from app.models.team import Team, TeamMember
from app.models.user import User
from app.schemas.team import TeamCreate, TeamJoin, TeamMemberResponse, TeamResponse
from app.security import get_current_user

router = APIRouter(prefix="/teams", tags=["teams"])


def _generate_unique_invite_code(db: Session) -> str:
    """Generate a short uppercase invite code that does not collide with existing teams."""
    for _ in range(10):
        code = secrets.token_hex(4).upper()
        if not db.query(Team).filter(Team.invite_code == code).first():
            return code
    raise HTTPException(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        detail="Could not generate unique invite code",
    )


def _serialize_team(team: Team) -> TeamResponse:
    """Build a TeamResponse including all member profiles."""
    members = [
        TeamMemberResponse(id=m.user.id, name=m.user.name, email=m.user.email)
        for m in team.members
    ]
    return TeamResponse(
        id=team.id,
        name=team.name,
        hackathon_end_time=team.hackathon_end_time,
        invite_code=team.invite_code,
        members=members,
    )


@router.post("", response_model=TeamResponse, status_code=status.HTTP_201_CREATED)
def create_team(
    payload: TeamCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new team and add the creator as its first member."""
    end_time_utc = payload.hackathon_end_time
    if end_time_utc.tzinfo is None:
        end_time_utc = end_time_utc.replace(tzinfo=timezone.utc)
    else:
        end_time_utc = end_time_utc.astimezone(timezone.utc)

    team = Team(
        name=payload.name.strip(),
        hackathon_end_time=end_time_utc,
        invite_code=_generate_unique_invite_code(db),
    )
    db.add(team)
    db.flush()

    membership = TeamMember(team_id=team.id, user_id=current_user.id)
    db.add(membership)
    db.add(TeamAlertConfig(team_id=team.id, creator_id=current_user.id))
    db.commit()
    db.refresh(team)

    return _serialize_team(team)


@router.get("", response_model=list[TeamResponse])
def list_my_teams(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all teams that the current user belongs to."""
    teams = (
        db.query(Team)
        .join(TeamMember, Team.id == TeamMember.team_id)
        .filter(TeamMember.user_id == current_user.id)
        .all()
    )
    return [_serialize_team(team) for team in teams]


@router.post("/join", response_model=TeamResponse)
def join_team(
    payload: TeamJoin,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Join an existing team using its invite code."""
    code = payload.invite_code.strip().upper()
    team = db.query(Team).filter(Team.invite_code == code).first()
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    existing_member = (
        db.query(TeamMember)
        .filter(TeamMember.team_id == team.id, TeamMember.user_id == current_user.id)
        .first()
    )
    if not existing_member:
        db.add(TeamMember(team_id=team.id, user_id=current_user.id))
        db.commit()
        db.refresh(team)

    return _serialize_team(team)


@router.get("/{team_id}", response_model=TeamResponse)
def get_team(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Fetch a team by ID if the current user is a member."""
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Team not found",
        )

    is_member = any(m.user_id == current_user.id for m in team.members)
    if not is_member:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team",
        )

    return _serialize_team(team)

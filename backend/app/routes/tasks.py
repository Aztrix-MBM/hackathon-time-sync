from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.task import Task
from app.models.team import Team, TeamMember
from app.models.user import User
from app.schemas.task import TaskCreate, TaskResponse, TaskUpdate
from app.security import get_current_user
from app.ws.broadcast import safe_broadcast

router = APIRouter(prefix="/teams/{team_id}/tasks", tags=["tasks"])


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


def _validate_assignee(team_id: int, assigned_to: int | None, db: Session):
    """Ensure assigned_to (if provided) belongs to the specified team."""
    if assigned_to is None:
        return
    member = (
        db.query(TeamMember)
        .filter(TeamMember.team_id == team_id, TeamMember.user_id == assigned_to)
        .first()
    )
    if not member:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assigned user is not a member of this team",
        )


def _serialize_task(task: Task) -> TaskResponse:
    """Convert a Task ORM row to TaskResponse."""
    return TaskResponse(
        id=task.id,
        team_id=task.team_id,
        title=task.title,
        status=task.status,
        assigned_to=task.assigned_to,
        assignee_name=task.assignee.name if task.assignee else None,
    )


@router.get("", response_model=list[TaskResponse])
def list_tasks(
    team_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all tasks for a team."""
    _require_team_member(team_id, current_user.id, db)
    tasks = db.query(Task).filter(Task.team_id == team_id).order_by(Task.id).all()
    return [_serialize_task(task) for task in tasks]


@router.post("", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    team_id: int,
    payload: TaskCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new task in a team and broadcast the update."""
    _require_team_member(team_id, current_user.id, db)
    _validate_assignee(team_id, payload.assigned_to, db)

    task = Task(
        team_id=team_id,
        title=payload.title.strip(),
        status=payload.status,
        assigned_to=payload.assigned_to,
    )
    db.add(task)
    db.commit()
    db.refresh(task)

    await safe_broadcast(team_id, "task_updated")
    return _serialize_task(task)


@router.put("/{task_id}", response_model=TaskResponse)
async def update_task(
    team_id: int,
    task_id: int,
    payload: TaskUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update a task belonging to team_id and broadcast the update."""
    _require_team_member(team_id, current_user.id, db)

    task = db.query(Task).filter(Task.id == task_id, Task.team_id == team_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    fields_set = payload.model_fields_set
    if "assigned_to" in fields_set:
        _validate_assignee(team_id, payload.assigned_to, db)
        task.assigned_to = payload.assigned_to

    if "title" in fields_set and payload.title is not None:
        task.title = payload.title.strip()

    if "status" in fields_set and payload.status is not None:
        task.status = payload.status

    db.commit()
    db.refresh(task)

    await safe_broadcast(team_id, "task_updated")
    return _serialize_task(task)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    team_id: int,
    task_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a task belonging to team_id and broadcast the update."""
    _require_team_member(team_id, current_user.id, db)

    task = db.query(Task).filter(Task.id == task_id, Task.team_id == team_id).first()
    if not task:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Task not found",
        )

    db.delete(task)
    db.commit()
    await safe_broadcast(team_id, "task_updated")

from pydantic import BaseModel, Field


class MeetingSuggestion(BaseModel):
    """Ranked meeting time suggestion derived from team availability overlap."""

    date: str
    start_time: str
    end_time: str
    duration_minutes: int
    free_member_names: list[str]
    all_free: bool
    reason: str


class TaskBreakdownRequest(BaseModel):
    """Request payload to generate hackathon tasks from a project goal."""

    goal: str = Field(..., min_length=5, max_length=500)
    create_tasks: bool = False


class TaskBreakdownResponse(BaseModel):
    """Generated task titles and whether they were persisted to the board."""

    source: str
    titles: list[str]
    created_count: int = 0

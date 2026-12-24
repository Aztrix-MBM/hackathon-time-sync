from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class TeamCreate(BaseModel):
    """Request payload for creating a team."""

    name: str = Field(..., min_length=1, max_length=100)
    hackathon_end_time: datetime


class TeamJoin(BaseModel):
    """Request payload for joining a team via invite code."""

    invite_code: str = Field(..., min_length=1, max_length=32)


class TeamMemberResponse(BaseModel):
    """Basic member info returned inside team details."""

    id: int
    name: str
    email: EmailStr


class TeamResponse(BaseModel):
    """Team details including invite code and members."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    hackathon_end_time: datetime
    invite_code: str
    members: list[TeamMemberResponse] = []

    @field_validator("hackathon_end_time", mode="before")
    @classmethod
    def ensure_utc_timezone(cls, value: datetime) -> datetime:
        # SQLite strips tzinfo on retrieval; re-attach UTC so clients parse it accurately.
        if isinstance(value, datetime) and value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value

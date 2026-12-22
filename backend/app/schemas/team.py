from datetime import datetime
from pydantic import BaseModel, ConfigDict, EmailStr, Field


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

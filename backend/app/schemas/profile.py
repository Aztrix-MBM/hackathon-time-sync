from pydantic import BaseModel, Field


class ProfileUpdate(BaseModel):
    """Payload to update the current user's hackathon discovery profile."""

    skills: str = Field(default="", max_length=200)
    available_hours: str = Field(default="", max_length=120)
    bio: str = Field(default="", max_length=240)
    is_open_for_hackathons: bool = False


class ProfileResponse(BaseModel):
    """Public teammate discovery card (omits private email)."""

    user_id: int
    name: str
    skills: str
    available_hours: str
    bio: str
    is_open_for_hackathons: bool

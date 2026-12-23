from datetime import date as date_type, time as time_type
from pydantic import BaseModel, ConfigDict, Field, model_validator


class AvailabilityCreate(BaseModel):
    """Payload to create a same-day availability slot."""

    date: date_type
    start_time: time_type
    end_time: time_type

    @model_validator(mode="after")
    def validate_same_day_range(self):
        # Reject overnight or zero-length slots; end_time must be strictly after start_time.
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time (same-day slots only)")
        return self


class AvailabilityRepeatCreate(BaseModel):
    """Payload to create a same-day availability slot across multiple consecutive days."""

    start_date: date_type
    days: int = Field(..., ge=1, le=14)
    start_time: time_type
    end_time: time_type
    weekdays_only: bool = False

    @model_validator(mode="after")
    def validate_same_day_range(self):
        if self.end_time <= self.start_time:
            raise ValueError("end_time must be after start_time (same-day slots only)")
        return self


class AvailabilityUpdate(BaseModel):
    """Payload to update an existing availability slot."""

    date: date_type | None = None
    start_time: time_type | None = None
    end_time: time_type | None = None


class AvailabilityResponse(BaseModel):
    """Serialized availability slot with user name."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_name: str
    team_id: int
    date: date_type
    start_time: time_type
    end_time: time_type


class OverlapSlot(BaseModel):
    """Time interval showing which team members are free and whether all are free."""

    date: date_type
    start_time: time_type
    end_time: time_type
    free_member_ids: list[int]
    free_member_names: list[str]
    all_free: bool

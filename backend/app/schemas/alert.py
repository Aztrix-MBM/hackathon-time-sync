from pydantic import BaseModel, Field


class AlertConfigUpdate(BaseModel):
    """Payload for the team creator to set their ntfy phone topic."""

    ntfy_topic: str = Field(default="", max_length=120)


class AlertConfigResponse(BaseModel):
    """Alert settings response; hides ntfy_topic from non-creators."""

    is_creator: bool
    ntfy_topic: str = ""

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class TeamAlertConfig(Base):
    """Stores the team creator's phone alert configuration (ntfy topic)."""

    __tablename__ = "team_alert_configs"

    team_id = Column(Integer, ForeignKey("teams.id", ondelete="CASCADE"), primary_key=True)
    creator_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    ntfy_topic = Column(String, nullable=False, default="")
    last_notified_signature = Column(String, nullable=False, default="")

    team = relationship("Team")
    creator = relationship("User")

from sqlalchemy import Boolean, Column, ForeignKey, Integer, String
from sqlalchemy.orm import relationship

from app.database import Base


class UserProfile(Base):
    """Optional hackathon availability & skills profile for teammate discovery."""

    __tablename__ = "user_profiles"

    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    skills = Column(String, nullable=False, default="")
    available_hours = Column(String, nullable=False, default="")
    bio = Column(String, nullable=False, default="")
    is_open_for_hackathons = Column(Boolean, nullable=False, default=False, index=True)

    user = relationship("User")

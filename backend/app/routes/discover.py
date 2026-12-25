from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.profile import UserProfile
from app.models.user import User
from app.schemas.profile import ProfileResponse, ProfileUpdate
from app.security import get_current_user

router = APIRouter(tags=["discover"])


def _serialize_profile(user: User, profile: UserProfile | None) -> ProfileResponse:
    """Build a ProfileResponse with defaults if the user has not saved a profile yet."""
    return ProfileResponse(
        user_id=user.id,
        name=user.name,
        skills=profile.skills if profile else "",
        available_hours=profile.available_hours if profile else "",
        bio=profile.bio if profile else "",
        is_open_for_hackathons=profile.is_open_for_hackathons if profile else False,
    )


@router.get("/profile/me", response_model=ProfileResponse)
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get the authenticated user's hackathon discovery profile."""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    return _serialize_profile(current_user, profile)


@router.put("/profile/me", response_model=ProfileResponse)
def update_my_profile(
    payload: ProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create or update the authenticated user's hackathon discovery profile."""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    if not profile:
        profile = UserProfile(user_id=current_user.id)
        db.add(profile)

    profile.skills = payload.skills.strip()
    profile.available_hours = payload.available_hours.strip()
    profile.bio = payload.bio.strip()
    profile.is_open_for_hackathons = payload.is_open_for_hackathons

    db.commit()
    db.refresh(profile)
    return _serialize_profile(current_user, profile)


@router.get("/discover/users", response_model=list[ProfileResponse])
def discover_users(
    skill: str | None = Query(default=None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List users who marked themselves open for hackathons, optionally filtered by skill."""
    query = (
        db.query(UserProfile, User)
        .join(User, User.id == UserProfile.user_id)
        .filter(UserProfile.is_open_for_hackathons.is_(True))
    )

    if skill and skill.strip():
        query = query.filter(UserProfile.skills.ilike(f"%{skill.strip()}%"))

    rows = query.order_by(User.name).all()
    return [_serialize_profile(user, profile) for profile, user in rows]

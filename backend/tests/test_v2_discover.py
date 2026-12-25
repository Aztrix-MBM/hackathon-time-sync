import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_v2_discover.db"
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-at-least-32-bytes-long")

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    """Create a fresh database schema before each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


client = TestClient(app)


def _signup(name: str, email: str) -> dict:
    res = client.post(
        "/auth/signup",
        json={"name": name, "email": email, "password": "password123"},
    )
    assert res.status_code == 201
    return res.json()


def _headers(auth_data: dict) -> dict:
    return {"Authorization": f"Bearer {auth_data['access_token']}"}


def test_discover_requires_auth():
    assert client.get("/profile/me").status_code == 401
    assert client.get("/discover/users").status_code == 401


def test_profile_update_and_discover_filtering():
    user_a = _signup("Ananya", "ananya@example.com")
    user_b = _signup("Bala", "bala@example.com")
    h_a, h_b = _headers(user_a), _headers(user_b)

    # Default profile is closed
    me_a = client.get("/profile/me", headers=h_a)
    assert me_a.status_code == 200
    assert me_a.json()["is_open_for_hackathons"] is False

    # User A opts in with skills and hours; User B stays closed
    upd_a = client.put(
        "/profile/me",
        json={
            "skills": "React, FastAPI",
            "available_hours": "6 PM - 10 PM IST",
            "bio": "Looking for weekend AI hackathons",
            "is_open_for_hackathons": True,
        },
        headers=h_a,
    )
    assert upd_a.status_code == 200
    assert upd_a.json()["is_open_for_hackathons"] is True

    # Only User A appears in discovery, and private email is not exposed
    listed = client.get("/discover/users", headers=h_b)
    assert listed.status_code == 200
    users = listed.json()
    assert len(users) == 1
    assert users[0]["name"] == "Ananya"
    assert "email" not in users[0]

    # Case-insensitive skill filter works
    react_match = client.get("/discover/users?skill=react", headers=h_b)
    assert react_match.status_code == 200
    assert len(react_match.json()) == 1

    no_match = client.get("/discover/users?skill=rust", headers=h_b)
    assert no_match.status_code == 200
    assert len(no_match.json()) == 0

    # Toggling off removes User A from discovery
    client.put(
        "/profile/me",
        json={
            "skills": "React, FastAPI",
            "available_hours": "6 PM - 10 PM IST",
            "bio": "",
            "is_open_for_hackathons": False,
        },
        headers=h_a,
    )
    assert client.get("/discover/users", headers=h_b).json() == []

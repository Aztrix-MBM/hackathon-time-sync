import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Ensure backend/ is on sys.path and use an isolated test database
BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_phase1.db"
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


def test_signup_login_and_wrong_password():
    signup_res = client.post(
        "/auth/signup",
        json={"name": "Arun", "email": "arun@example.com", "password": "secret123"},
    )
    assert signup_res.status_code == 201
    data = signup_res.json()
    assert data["user"]["email"] == "arun@example.com"
    assert "access_token" in data

    # Duplicate email should fail clearly
    dup_res = client.post(
        "/auth/signup",
        json={"name": "Arun 2", "email": "arun@example.com", "password": "secret123"},
    )
    assert dup_res.status_code == 400
    assert dup_res.json()["detail"] == "Email already registered"

    # Wrong password should return 401 with clear error
    bad_login = client.post(
        "/auth/login",
        json={"email": "arun@example.com", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401
    assert bad_login.json()["detail"] == "Invalid email or password"

    # Valid login
    good_login = client.post(
        "/auth/login",
        json={"email": "arun@example.com", "password": "secret123"},
    )
    assert good_login.status_code == 200
    assert "access_token" in good_login.json()


def test_protected_routes_require_jwt():
    res = client.get("/teams")
    assert res.status_code == 401


def test_create_join_and_get_team():
    # User 1 signs up and creates a team
    u1 = client.post(
        "/auth/signup",
        json={"name": "Priya", "email": "priya@example.com", "password": "password1"},
    ).json()
    headers1 = {"Authorization": f"Bearer {u1['access_token']}"}

    create_res = client.post(
        "/teams",
        json={
            "name": "Team Alpha",
            "hackathon_end_time": "2026-12-25T18:00:00Z",
        },
        headers=headers1,
    )
    assert create_res.status_code == 201
    team = create_res.json()
    assert team["name"] == "Team Alpha"
    assert len(team["invite_code"]) == 8
    assert len(team["members"]) == 1

    # User 2 signs up and joins via invite code
    u2 = client.post(
        "/auth/signup",
        json={"name": "Karthik", "email": "karthik@example.com", "password": "password2"},
    ).json()
    headers2 = {"Authorization": f"Bearer {u2['access_token']}"}

    # Invalid invite code returns clear error
    bad_join = client.post(
        "/teams/join",
        json={"invite_code": "INVALID9"},
        headers=headers2,
    )
    assert bad_join.status_code == 404
    assert bad_join.json()["detail"] == "Team not found"

    # Valid invite code joins team
    join_res = client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=headers2,
    )
    assert join_res.status_code == 200
    joined_team = join_res.json()
    assert len(joined_team["members"]) == 2

    # User 2 can fetch team details
    get_res = client.get(f"/teams/{team['id']}", headers=headers2)
    assert get_res.status_code == 200
    assert get_res.json()["id"] == team["id"]

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_v2_repeat.db"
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


def test_repeat_availability_7_days_and_dedup():
    user = _signup("User A", "repeata@example.com")
    h = _headers(user)
    team = client.post(
        "/teams",
        json={"name": "Repeat Squad", "hackathon_end_time": "2026-12-30T18:00:00Z"},
        headers=h,
    ).json()

    # Repeat 7 days starting Wednesday 2026-12-23
    res = client.post(
        f"/teams/{team['id']}/availability/repeat",
        json={
            "start_date": "2026-12-23",
            "days": 7,
            "start_time": "18:00:00",
            "end_time": "20:00:00",
            "weekdays_only": False,
        },
        headers=h,
    )
    assert res.status_code == 201
    assert len(res.json()) == 7

    # Re-running the same repeat skips exact duplicates
    dup = client.post(
        f"/teams/{team['id']}/availability/repeat",
        json={
            "start_date": "2026-12-23",
            "days": 7,
            "start_time": "18:00:00",
            "end_time": "20:00:00",
            "weekdays_only": False,
        },
        headers=h,
    )
    assert dup.status_code == 201
    assert len(dup.json()) == 0


def test_repeat_weekdays_only_and_guards():
    user = _signup("User B", "repeatb@example.com")
    outsider = _signup("Outsider", "repeatout@example.com")
    h = _headers(user)
    team = client.post(
        "/teams",
        json={"name": "Weekday Squad", "hackathon_end_time": "2026-12-30T18:00:00Z"},
        headers=h,
    ).json()

    # 7 days from Wed 2026-12-23 includes Sat 12-26 and Sun 12-27 -> 5 weekdays
    res = client.post(
        f"/teams/{team['id']}/availability/repeat",
        json={
            "start_date": "2026-12-23",
            "days": 7,
            "start_time": "19:00:00",
            "end_time": "21:00:00",
            "weekdays_only": True,
        },
        headers=h,
    )
    assert res.status_code == 201
    assert len(res.json()) == 5

    # Non-member -> 403
    assert (
        client.post(
            f"/teams/{team['id']}/availability/repeat",
            json={
                "start_date": "2026-12-23",
                "days": 3,
                "start_time": "19:00:00",
                "end_time": "21:00:00",
            },
            headers=_headers(outsider),
        ).status_code
        == 403
    )

    # Overnight or invalid days -> 422
    assert (
        client.post(
            f"/teams/{team['id']}/availability/repeat",
            json={
                "start_date": "2026-12-23",
                "days": 30,
                "start_time": "19:00:00",
                "end_time": "21:00:00",
            },
            headers=h,
        ).status_code
        == 422
    )

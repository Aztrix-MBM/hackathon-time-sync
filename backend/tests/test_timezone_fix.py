from datetime import datetime, timezone
import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_timezone_fix.db"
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


def test_team_end_time_preserves_utc_offset_with_sqlite():
    user = client.post(
        "/auth/signup",
        json={"name": "TZ Tester", "email": "tz@example.com", "password": "password123"},
    ).json()
    headers = {"Authorization": f"Bearer {user['access_token']}"}

    # Submitting 18:00 IST (+05:30) equals 12:30 UTC
    created = client.post(
        "/teams",
        json={"name": "IST Squad", "hackathon_end_time": "2026-12-25T18:00:00+05:30"},
        headers=headers,
    )
    assert created.status_code == 201
    returned_str = created.json()["hackathon_end_time"]
    parsed = datetime.fromisoformat(returned_str)
    assert parsed.tzinfo is not None
    assert parsed.astimezone(timezone.utc) == datetime(2026, 12, 25, 12, 30, 0, tzinfo=timezone.utc)

    # Fetching via GET /teams must also preserve UTC offset
    listed = client.get("/teams", headers=headers)
    assert listed.status_code == 200
    listed_parsed = datetime.fromisoformat(listed.json()[0]["hackathon_end_time"])
    assert listed_parsed.tzinfo is not None
    assert listed_parsed.astimezone(timezone.utc) == datetime(2026, 12, 25, 12, 30, 0, tzinfo=timezone.utc)

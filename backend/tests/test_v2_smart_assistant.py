import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_v2_assistant.db"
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


def test_meeting_suggestions_ranking_and_guard():
    u1 = _signup("User 1", "sm1@example.com")
    u2 = _signup("User 2", "sm2@example.com")
    outsider = _signup("Outsider", "smout@example.com")

    team = client.post(
        "/teams",
        json={"name": "Smart Team", "hackathon_end_time": "2026-12-28T18:00:00Z"},
        headers=_headers(u1),
    ).json()
    client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=_headers(u2),
    )

    # Day 1: all free for 60 mins (11:00-12:00); partial for 120 mins (13:00-15:00)
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-26", "start_time": "10:00:00", "end_time": "12:00:00"},
        headers=_headers(u1),
    )
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-26", "start_time": "11:00:00", "end_time": "15:00:00"},
        headers=_headers(u2),
    )

    # Non-member -> 403
    assert (
        client.get(
            f"/teams/{team['id']}/suggestions/meetings",
            headers=_headers(outsider),
        ).status_code
        == 403
    )

    res = client.get(
        f"/teams/{team['id']}/suggestions/meetings",
        headers=_headers(u1),
    )
    assert res.status_code == 200
    suggestions = res.json()
    assert len(suggestions) == 3
    # Top suggestion must be the all_free 11:00-12:00 window
    assert suggestions[0]["all_free"] is True
    assert suggestions[0]["start_time"] == "11:00"
    assert suggestions[0]["end_time"] == "12:00"
    assert suggestions[0]["duration_minutes"] == 60


def test_task_breakdown_fallback_and_ws_broadcast(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    u1 = _signup("Lead", "bd1@example.com")
    u2 = _signup("Dev", "bd2@example.com")
    team = client.post(
        "/teams",
        json={"name": "AI Team", "hackathon_end_time": "2026-12-28T18:00:00Z"},
        headers=_headers(u1),
    ).json()
    client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=_headers(u2),
    )

    # Preview only (create_tasks=False)
    preview = client.post(
        f"/teams/{team['id']}/tasks/breakdown",
        json={"goal": "Build a realtime auth and task sync app", "create_tasks": False},
        headers=_headers(u1),
    )
    assert preview.status_code == 200
    assert preview.json()["source"] == "smart-template"
    assert len(preview.json()["titles"]) >= 4
    assert preview.json()["created_count"] == 0

    # Persist to board and verify WS broadcast
    with client.websocket_connect(
        f"/ws/team/{team['id']}?token={u2['access_token']}"
    ) as ws_u2:
        created = client.post(
            f"/teams/{team['id']}/tasks/breakdown",
            json={"goal": "Build a realtime auth and task sync app", "create_tasks": True},
            headers=_headers(u1),
        )
        assert created.status_code == 200
        assert created.json()["created_count"] == len(created.json()["titles"])
        assert ws_u2.receive_json() == {"type": "task_updated", "team_id": team["id"]}

    tasks = client.get(f"/teams/{team['id']}/tasks", headers=_headers(u1)).json()
    assert len(tasks) == created.json()["created_count"]

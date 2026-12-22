import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_phase4.db"
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-at-least-32-bytes-long")

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.ws.manager import manager  # noqa: E402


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


def _create_team(user: dict, name: str = "Task Team") -> dict:
    res = client.post(
        "/teams",
        json={"name": name, "hackathon_end_time": "2026-12-25T18:00:00Z"},
        headers=_headers(user),
    )
    assert res.status_code == 201
    return res.json()


def test_task_crud_and_cross_team_404():
    user_a = _signup("User A", "taska@example.com")
    team_a = _create_team(user_a, "Team A")
    team_b = _create_team(user_a, "Team B")
    h_a = _headers(user_a)

    # Create task in Team B
    task_b = client.post(
        f"/teams/{team_b['id']}/tasks",
        json={"title": "Team B Secret Task"},
        headers=h_a,
    )
    assert task_b.status_code == 201
    task_b_id = task_b.json()["id"]

    # User A tries to PUT/DELETE Team B's task_id using Team A's URL -> 404 Task not found
    cross_put = client.put(
        f"/teams/{team_a['id']}/tasks/{task_b_id}",
        json={"status": "doing"},
        headers=h_a,
    )
    assert cross_put.status_code == 404
    assert cross_put.json()["detail"] == "Task not found"

    cross_del = client.delete(
        f"/teams/{team_a['id']}/tasks/{task_b_id}",
        headers=h_a,
    )
    assert cross_del.status_code == 404
    assert cross_del.json()["detail"] == "Task not found"

    # Normal CRUD on Team A
    created = client.post(
        f"/teams/{team_a['id']}/tasks",
        json={"title": "Build Kanban", "assigned_to": user_a["user"]["id"]},
        headers=h_a,
    )
    assert created.status_code == 201
    task_id = created.json()["id"]
    assert created.json()["status"] == "todo"
    assert created.json()["assignee_name"] == "User A"

    listed = client.get(f"/teams/{team_a['id']}/tasks", headers=h_a)
    assert listed.status_code == 200
    assert len(listed.json()) == 1

    moved = client.put(
        f"/teams/{team_a['id']}/tasks/{task_id}",
        json={"status": "doing"},
        headers=h_a,
    )
    assert moved.status_code == 200
    assert moved.json()["status"] == "doing"

    deleted = client.delete(f"/teams/{team_a['id']}/tasks/{task_id}", headers=h_a)
    assert deleted.status_code == 204


def test_assignee_validation_and_non_member_guards():
    user_a = _signup("User A", "assigna@example.com")
    outsider = _signup("Outsider", "assignout@example.com")
    team_a = _create_team(user_a, "Team Alpha")
    h_a = _headers(user_a)
    h_out = _headers(outsider)

    # Non-member cannot access task routes (403)
    assert client.get(f"/teams/{team_a['id']}/tasks", headers=h_out).status_code == 403
    assert (
        client.post(
            f"/teams/{team_a['id']}/tasks",
            json={"title": "Hack"},
            headers=h_out,
        ).status_code
        == 403
    )

    # Assigning to non-member on POST returns 400
    bad_post = client.post(
        f"/teams/{team_a['id']}/tasks",
        json={"title": "Invalid Assign", "assigned_to": outsider["user"]["id"]},
        headers=h_a,
    )
    assert bad_post.status_code == 400

    # Invalid status returns 422
    bad_status = client.post(
        f"/teams/{team_a['id']}/tasks",
        json={"title": "Bad Status", "status": "archived"},
        headers=h_a,
    )
    assert bad_status.status_code == 422

    # Valid create, then assigning to non-member on PUT returns 400
    valid = client.post(
        f"/teams/{team_a['id']}/tasks",
        json={"title": "Valid Task"},
        headers=h_a,
    )
    assert valid.status_code == 201
    task_id = valid.json()["id"]

    bad_put = client.put(
        f"/teams/{team_a['id']}/tasks/{task_id}",
        json={"assigned_to": outsider["user"]["id"]},
        headers=h_a,
    )
    assert bad_put.status_code == 400


def test_task_ws_broadcast_and_failure_safety(monkeypatch):
    user_a = _signup("User A", "wsta@example.com")
    user_b = _signup("User B", "wstb@example.com")
    team = _create_team(user_a, "WS Task Squad")
    client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=_headers(user_b),
    )
    h_a = _headers(user_a)

    with client.websocket_connect(
        f"/ws/team/{team['id']}?token={user_b['access_token']}"
    ) as ws_b:
        c_res = client.post(
            f"/teams/{team['id']}/tasks",
            json={"title": "Sync Task"},
            headers=h_a,
        )
        assert c_res.status_code == 201
        task_id = c_res.json()["id"]
        assert ws_b.receive_json() == {"type": "task_updated", "team_id": team["id"]}

        u_res = client.put(
            f"/teams/{team['id']}/tasks/{task_id}",
            json={"status": "done"},
            headers=h_a,
        )
        assert u_res.status_code == 200
        assert ws_b.receive_json() == {"type": "task_updated", "team_id": team["id"]}

        d_res = client.delete(f"/teams/{team['id']}/tasks/{task_id}", headers=h_a)
        assert d_res.status_code == 204
        assert ws_b.receive_json() == {"type": "task_updated", "team_id": team["id"]}

    # Broadcast failure must not break HTTP response
    async def failing_broadcast(team_id: int, message: dict):
        raise RuntimeError("Simulated broadcast failure")

    monkeypatch.setattr(manager, "broadcast", failing_broadcast)
    safe_res = client.post(
        f"/teams/{team['id']}/tasks",
        json={"title": "Resilient Task"},
        headers=h_a,
    )
    assert safe_res.status_code == 201

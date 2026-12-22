from datetime import datetime, timedelta, timezone
import os
import sys
from pathlib import Path

import jwt
import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_phase3.db"
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-at-least-32-bytes-long")

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.security import JWT_ALGORITHM, JWT_SECRET  # noqa: E402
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


def _create_team_with_members():
    user_a = _signup("User A", "wsa@example.com")
    user_b = _signup("User B", "wsb@example.com")
    team = client.post(
        "/teams",
        json={"name": "WS Squad", "hackathon_end_time": "2026-12-25T18:00:00Z"},
        headers=_headers(user_a),
    ).json()
    client.post(
        "/teams/join",
        json={"invite_code": team["invite_code"]},
        headers=_headers(user_b),
    )
    return team, user_a, user_b


def test_ws_rejects_missing_invalid_and_expired_tokens():
    team, user_a, _ = _create_team_with_members()

    # Missing token -> 1008
    with pytest.raises(WebSocketDisconnect) as exc_missing:
        with client.websocket_connect(f"/ws/team/{team['id']}"):
            pass
    assert exc_missing.value.code == 1008

    # Invalid token -> 1008
    with pytest.raises(WebSocketDisconnect) as exc_invalid:
        with client.websocket_connect(f"/ws/team/{team['id']}?token=not-a-valid-jwt"):
            pass
    assert exc_invalid.value.code == 1008

    # Expired token -> 1008
    expired_token = jwt.encode(
        {
            "sub": str(user_a["user"]["id"]),
            "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        },
        JWT_SECRET,
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(WebSocketDisconnect) as exc_expired:
        with client.websocket_connect(f"/ws/team/{team['id']}?token={expired_token}"):
            pass
    assert exc_expired.value.code == 1008


def test_ws_rejects_non_member():
    team, _, _ = _create_team_with_members()
    outsider = _signup("Outsider", "outsider_ws@example.com")

    with pytest.raises(WebSocketDisconnect) as exc_non_member:
        with client.websocket_connect(
            f"/ws/team/{team['id']}?token={outsider['access_token']}"
        ):
            pass
    assert exc_non_member.value.code == 1008


def test_ws_broadcasts_on_availability_create_update_delete():
    team, user_a, user_b = _create_team_with_members()
    h_a = _headers(user_a)

    with client.websocket_connect(
        f"/ws/team/{team['id']}?token={user_b['access_token']}"
    ) as ws_b:
        # Create
        create_res = client.post(
            f"/teams/{team['id']}/availability",
            json={"date": "2026-12-23", "start_time": "10:00:00", "end_time": "12:00:00"},
            headers=h_a,
        )
        assert create_res.status_code == 201
        slot_id = create_res.json()["id"]
        assert ws_b.receive_json() == {"type": "availability_updated", "team_id": team["id"]}

        # Update
        update_res = client.put(
            f"/teams/{team['id']}/availability/{slot_id}",
            json={"end_time": "13:00:00"},
            headers=h_a,
        )
        assert update_res.status_code == 200
        assert ws_b.receive_json() == {"type": "availability_updated", "team_id": team["id"]}

        # Delete
        delete_res = client.delete(
            f"/teams/{team['id']}/availability/{slot_id}",
            headers=h_a,
        )
        assert delete_res.status_code == 204
        assert ws_b.receive_json() == {"type": "availability_updated", "team_id": team["id"]}


def test_broadcast_failure_does_not_fail_http_response(monkeypatch):
    team, user_a, _ = _create_team_with_members()
    h_a = _headers(user_a)

    async def failing_broadcast(team_id: int, message: dict):
        raise RuntimeError("Simulated WebSocket broadcast failure")

    monkeypatch.setattr(manager, "broadcast", failing_broadcast)

    create_res = client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "09:00:00", "end_time": "11:00:00"},
        headers=h_a,
    )
    assert create_res.status_code == 201
    slot_id = create_res.json()["id"]

    update_res = client.put(
        f"/teams/{team['id']}/availability/{slot_id}",
        json={"end_time": "12:00:00"},
        headers=h_a,
    )
    assert update_res.status_code == 200

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_v2_alerts.db"
os.environ.setdefault("JWT_SECRET", "test-jwt-secret-key-at-least-32-bytes-long")

from app.database import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.routes import alerts as alerts_route  # noqa: E402


@pytest.fixture(autouse=True)
def reset_database():
    """Create a fresh database schema before each test."""
    alerts_route._last_sent_at.clear()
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


def test_only_creator_can_configure_alerts_and_receives_all_free_push(monkeypatch):
    sent_pushes = []

    async def mock_send_ntfy(topic: str, title: str, message: str):
        sent_pushes.append({"topic": topic, "title": title, "message": message})

    monkeypatch.setattr(alerts_route, "send_ntfy_push", mock_send_ntfy)

    creator = _signup("Creator", "creator@example.com")
    member = _signup("Member", "member@example.com")
    h_c, h_m = _headers(creator), _headers(member)

    team = client.post(
        "/teams",
        json={"name": "Alert Squad", "hackathon_end_time": "2026-12-28T18:00:00Z"},
        headers=h_c,
    ).json()
    client.post("/teams/join", json={"invite_code": team["invite_code"]}, headers=h_m)

    # Creator sees is_creator=True and can set ntfy_topic
    assert client.get(f"/teams/{team['id']}/alerts", headers=h_c).json()["is_creator"] is True
    put_c = client.put(
        f"/teams/{team['id']}/alerts",
        json={"ntfy_topic": "aztrix-alert-123"},
        headers=h_c,
    )
    assert put_c.status_code == 200
    assert put_c.json()["ntfy_topic"] == "aztrix-alert-123"

    # Non-creator sees is_creator=False (topic hidden) and gets 403 on PUT
    get_m = client.get(f"/teams/{team['id']}/alerts", headers=h_m).json()
    assert get_m == {"is_creator": False, "ntfy_topic": ""}
    assert (
        client.put(
            f"/teams/{team['id']}/alerts",
            json={"ntfy_topic": "hijack-topic"},
            headers=h_m,
        ).status_code
        == 403
    )

    # Creator marks 10:00-12:00 -> only 1 of 2 free, no push yet
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-26", "start_time": "10:00:00", "end_time": "12:00:00"},
        headers=h_c,
    )
    assert len(sent_pushes) == 0

    # Member marks 11:00-13:00 -> 11:00-12:00 is All Free -> creator gets phone push!
    with client.websocket_connect(
        f"/ws/team/{team['id']}?token={creator['access_token']}"
    ) as ws_c:
        client.post(
            f"/teams/{team['id']}/availability",
            json={"date": "2026-12-26", "start_time": "11:00:00", "end_time": "13:00:00"},
            headers=h_m,
        )
        msg1 = ws_c.receive_json()
        msg2 = ws_c.receive_json()
        types = {msg1["type"], msg2["type"]}
        assert "availability_updated" in types
        assert "all_free_alert" in types

    assert len(sent_pushes) == 1
    assert sent_pushes[0]["topic"] == "aztrix-alert-123"
    assert "Let's crack it!" in sent_pushes[0]["message"]

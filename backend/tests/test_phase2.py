import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_DIR))
os.environ["DATABASE_URL"] = "sqlite:///./test_phase2.db"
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


def _create_team_with_members(member_count: int = 2):
    users = [_signup(f"User{i}", f"user{i}@example.com") for i in range(1, member_count + 1)]
    team = client.post(
        "/teams",
        json={"name": "Sync Squad", "hackathon_end_time": "2026-12-25T18:00:00Z"},
        headers=_headers(users[0]),
    ).json()

    for user in users[1:]:
        client.post(
            "/teams/join",
            json={"invite_code": team["invite_code"]},
            headers=_headers(user),
        )
    return team, users


def test_reject_overnight_and_invalid_slots():
    team, users = _create_team_with_members(1)
    h = _headers(users[0])

    # Overnight slot (22:00 -> 02:00) must be rejected
    overnight = client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "22:00:00", "end_time": "02:00:00"},
        headers=h,
    )
    assert overnight.status_code == 422

    # Zero-length slot (10:00 -> 10:00) must be rejected
    zero_len = client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "10:00:00", "end_time": "10:00:00"},
        headers=h,
    )
    assert zero_len.status_code == 422

    # Valid create, then invalid overnight update must return 400
    valid = client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "10:00:00", "end_time": "12:00:00"},
        headers=h,
    )
    assert valid.status_code == 201
    slot_id = valid.json()["id"]

    bad_update = client.put(
        f"/teams/{team['id']}/availability/{slot_id}",
        json={"start_time": "23:00:00", "end_time": "01:00:00"},
        headers=h,
    )
    assert bad_update.status_code == 400


def test_team_membership_and_ownership_checks():
    team, users = _create_team_with_members(2)
    outsider = _signup("Outsider", "outsider@example.com")

    # Member 1 creates a slot
    created = client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "09:00:00", "end_time": "11:00:00"},
        headers=_headers(users[0]),
    )
    assert created.status_code == 201
    slot_id = created.json()["id"]

    # Non-member receives 403 on GET, POST, PUT, DELETE availability and GET overlap
    outsider_h = _headers(outsider)
    assert client.get(f"/teams/{team['id']}/availability", headers=outsider_h).status_code == 403
    assert (
        client.post(
            f"/teams/{team['id']}/availability",
            json={"date": "2026-12-23", "start_time": "12:00:00", "end_time": "13:00:00"},
            headers=outsider_h,
        ).status_code
        == 403
    )
    assert (
        client.put(
            f"/teams/{team['id']}/availability/{slot_id}",
            json={"end_time": "12:00:00"},
            headers=outsider_h,
        ).status_code
        == 403
    )
    assert client.delete(f"/teams/{team['id']}/availability/{slot_id}", headers=outsider_h).status_code == 403
    assert client.get(f"/teams/{team['id']}/overlap", headers=outsider_h).status_code == 403

    # Team member 2 cannot edit or delete member 1's slot (403)
    m2_h = _headers(users[1])
    assert (
        client.put(
            f"/teams/{team['id']}/availability/{slot_id}",
            json={"end_time": "12:00:00"},
            headers=m2_h,
        ).status_code
        == 403
    )
    assert client.delete(f"/teams/{team['id']}/availability/{slot_id}", headers=m2_h).status_code == 403

    # Member 1 can update and delete their own slot
    upd = client.put(
        f"/teams/{team['id']}/availability/{slot_id}",
        json={"end_time": "12:00:00"},
        headers=_headers(users[0]),
    )
    assert upd.status_code == 200
    assert upd.json()["end_time"] == "12:00:00"

    delete_res = client.delete(
        f"/teams/{team['id']}/availability/{slot_id}",
        headers=_headers(users[0]),
    )
    assert delete_res.status_code == 204


def test_overlap_three_members_cases():
    team, users = _create_team_with_members(3)
    u1_h, u2_h, u3_h = _headers(users[0]), _headers(users[1]), _headers(users[2])

    # Day 1: User1 (09:00-13:00), User2 (10:00-14:00), User3 (11:00-12:00)
    # Expected:
    # - 09:00-10:00 -> 1 free (all_free=False)
    # - 10:00-11:00 -> 2 free (all_free=False)
    # - 11:00-12:00 -> 3 free (all_free=True)
    # - 12:00-13:00 -> 2 free (all_free=False)
    # - 13:00-14:00 -> 1 free (all_free=False)
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "09:00:00", "end_time": "13:00:00"},
        headers=u1_h,
    )
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "10:00:00", "end_time": "14:00:00"},
        headers=u2_h,
    )
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "11:00:00", "end_time": "12:00:00"},
        headers=u3_h,
    )

    # Day 2: Only User1 and User2 mark slots; User3 has no slot at all -> all_free must be False
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-24", "start_time": "15:00:00", "end_time": "17:00:00"},
        headers=u1_h,
    )
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-24", "start_time": "15:00:00", "end_time": "17:00:00"},
        headers=u2_h,
    )

    res = client.get(f"/teams/{team['id']}/overlap", headers=u1_h)
    assert res.status_code == 200
    overlaps = res.json()

    day1 = [s for s in overlaps if s["date"] == "2026-12-23"]
    assert [(s["start_time"], s["end_time"], len(s["free_member_ids"]), s["all_free"]) for s in day1] == [
        ("09:00:00", "10:00:00", 1, False),
        ("10:00:00", "11:00:00", 2, False),
        ("11:00:00", "12:00:00", 3, True),
        ("12:00:00", "13:00:00", 2, False),
        ("13:00:00", "14:00:00", 1, False),
    ]

    day2 = [s for s in overlaps if s["date"] == "2026-12-24"]
    assert len(day2) == 1
    assert day2[0]["free_member_ids"] == [users[0]["user"]["id"], users[1]["user"]["id"]]
    assert day2[0]["all_free"] is False


def test_merge_overlapping_and_adjacent_user_intervals():
    team, users = _create_team_with_members(2)
    u1_h, u2_h = _headers(users[0]), _headers(users[1])

    # User1 submits overlapping slots (10:00-12:00 and 11:00-13:00) -> should merge to 10:00-13:00
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "10:00:00", "end_time": "12:00:00"},
        headers=u1_h,
    )
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "11:00:00", "end_time": "13:00:00"},
        headers=u1_h,
    )

    # User2 submits adjacent slots (10:00-12:00 and 12:00-14:00) -> should merge to 10:00-14:00
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "10:00:00", "end_time": "12:00:00"},
        headers=u2_h,
    )
    client.post(
        f"/teams/{team['id']}/availability",
        json={"date": "2026-12-23", "start_time": "12:00:00", "end_time": "14:00:00"},
        headers=u2_h,
    )

    res = client.get(f"/teams/{team['id']}/overlap", headers=u1_h)
    assert res.status_code == 200
    overlaps = res.json()

    # Expected: 10:00-13:00 both free (all_free=True), 13:00-14:00 only User2 free (all_free=False)
    assert [(s["start_time"], s["end_time"], len(s["free_member_ids"]), s["all_free"]) for s in overlaps] == [
        ("10:00:00", "13:00:00", 2, True),
        ("13:00:00", "14:00:00", 1, False),
    ]

import hashlib
import hmac
import json
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
import pytest
from fastapi.testclient import TestClient

from src.core.config import Settings
from src.web.app import create_app

SECRET = "laboratory-test-secret-with-at-least-32-bytes"
ROLES = {role: str(uuid4()) for role in ("admin", "professor", "student", "other")}


@pytest.fixture
def scenario():
    now = [datetime(2026, 10, 11, 12, tzinfo=UTC)]
    settings = Settings(database_url="memory", jwt_algorithm="HS256", jwt_key=SECRET, webhook_key=SECRET)
    with TestClient(create_app(settings, clock=lambda: now[0])) as client:
        yield client, now


def request(client, role, method, path, body=None, key=None):
    token = jwt.encode({"sub": ROLES[role], "role": "student" if role == "other" else role,
                        "iss": "course-labs", "aud": "course-service", "exp": int(time.time()) + 600}, SECRET)
    headers = {"Authorization": f"Bearer {token}", "Idempotency-Key": key or str(uuid4())}
    return client.request(method, "/api/v1/" + path, json=body, headers=headers)


def setup_course(client):
    course = {"title": "Introduction to backend", "description": "A full semester of backend development",
              "teacher_id": ROLES["professor"], "status": "ACTIVE"}
    response = request(client, "admin", "POST", "courses", course)
    assert response.status_code == 201, response.text
    cid = response.json()["id"]
    assert request(client, "admin", "POST", f"courses/{cid}/students/{ROLES['student']}").status_code == 201
    assignment = {"course_id": cid, "title": "REST", "description": "Implement the API", "attempts_limit": 3,
                  "date_start": "2026-10-10", "date_end": "2026-10-12", "materials_url": "https://example.org/materials"}
    response = request(client, "professor", "POST", "assignments", assignment)
    assert response.status_code == 201, response.text
    return cid, response.json()["id"]


def submit(client, aid, key=None):
    return request(client, "student", "POST", "submissions", {"assignment_id": aid,
                   "repository_url": "https://example.org/repository", "revision": "a" * 40}, key)


def event(client, body, valid=True):
    payload = json.dumps(body).encode()
    timestamp = str(int(time.time()))
    signature = hmac.new(SECRET.encode(), timestamp.encode() + b"." + payload, hashlib.sha256).hexdigest()
    return client.post("/api/v1/webhooks/checks", content=payload, headers={"Content-Type": "application/json",
                       "X-Timestamp": timestamp, "X-Signature": signature if valid else "invalid"})


def complete(client, attempt, score):
    body = {"event_id": str(uuid4()), "submission_id": attempt["id"], "run_id": attempt["run_id"],
            "status": "COMPLETED", "mark": score, "verdict": "PASSED", "feedback": "Checked"}
    assert event(client, body, False).status_code == 401
    assert event(client, body).status_code == 204
    assert event(client, body).status_code == 204


@pytest.mark.parametrize("explicit", [True, False])
def test_selection_and_final_grade(scenario, explicit):
    client, now = scenario
    cid, aid = setup_course(client)
    key = str(uuid4())
    first = submit(client, aid, key).json()
    assert submit(client, aid, key).json() == first
    complete(client, first, 40)
    now[0] += timedelta(seconds=1)
    second = submit(client, aid).json()
    complete(client, second, 90)
    now[0] += timedelta(seconds=1)
    third = submit(client, aid).json()
    complete(client, third, 90)
    assert submit(client, aid).status_code == 409
    if explicit:
        assert request(client, "student", "PUT", f"assignments/{aid}/my-selection", {"submission_id": first["id"]}).status_code == 200
    now[0] = datetime(2026, 10, 12, 21, tzinfo=UTC)
    selection = request(client, "professor", "GET", f"assignments/{aid}/students/{ROLES['student']}/selection").json()
    winner = first if explicit else third
    assert selection == {"status": "SELECTED", "submission_id": winner["id"]}
    path = f"submissions/{winner['id']}/review"
    grade = {"mark": 85, "status": "PASSED", "feedback": "Good work"}
    assert request(client, "professor", "POST", path, grade).status_code == 201
    assert request(client, "professor", "PATCH", path, {"mark": 91}).status_code == 200
    assert [r["type"] for r in request(client, "student", "GET", path).json()] == ["auto", "manual"]
    assert request(client, "other", "GET", path).status_code == 403
    assert request(client, "student", "GET", f"submissions/{first['id']}").status_code == 200
    assert request(client, "other", "GET", f"submissions/{first['id']}/artifacts").status_code == 403
    assert request(client, "student", "GET", f"submissions?assignment_id={aid}&limit=1").json()["pagination"]["total"] == 3


def test_catalog_and_missing_attempt(scenario):
    client, now = scenario
    cid, aid = setup_course(client)
    assert request(client, "other", "GET", "courses").json()["data"] == []
    assert request(client, "student", "GET", f"courses/{cid}").status_code == 200
    assert request(client, "student", "GET", "assignments").json()["data"][0]["id"] == aid
    assert request(client, "student", "GET", f"assignments/{aid}").status_code == 200
    assert request(client, "professor", "GET", f"courses/{cid}/students").json() == [ROLES["student"]]
    now[0] += timedelta(days=2)
    assert request(client, "student", "GET", f"assignments/{aid}/students/{ROLES['student']}/selection").json()["status"] == "NOT_COMPLETED"
    assert submit(client, aid).status_code == 409
    course = {"title": "Advanced backend design", "teacher_id": ROLES["professor"], "description": "A full semester of advanced backend design", "status": "ACTIVE"}
    assert request(client, "admin", "PUT", f"courses/{cid}", course).status_code == 200
    assert request(client, "professor", "PATCH", f"courses/{cid}", {"title": "Advanced backend testing"}).status_code == 200
    assert request(client, "professor", "PATCH", f"assignments/{aid}", {"title": "Storage"}).status_code == 200
    assert request(client, "professor", "DELETE", f"assignments/{aid}").status_code == 204
    assert request(client, "admin", "DELETE", f"courses/{cid}/students/{ROLES['student']}").status_code == 204
    assert request(client, "admin", "DELETE", f"courses/{cid}").status_code == 204

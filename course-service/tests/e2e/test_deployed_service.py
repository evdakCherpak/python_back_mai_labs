import hashlib
import hmac
import json
import os
import time
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import jwt


def test_student_submission_on_deployed_stack():
    secret = os.environ["COURSE_JWT_KEY"]
    hook_secret = os.environ["COURSE_WEBHOOK_KEY"]
    actors = {role: str(uuid4()) for role in ("admin", "professor", "student", "other")}

    def headers(role):
        token = jwt.encode(
            {
                "sub": actors[role],
                "role": "student" if role == "other" else role,
                "iss": "course-labs",
                "aud": "course-service",
                "exp": int(time.time()) + 300,
            },
            secret,
            algorithm="HS256",
        )
        return {"Authorization": f"Bearer {token}", "Idempotency-Key": str(uuid4())}

    with httpx.Client(base_url=os.environ["COURSE_E2E_URL"], timeout=10) as client:
        assert client.get("/service").json() == {"healthy": True}
        assert client.get("/api/v1/courses").status_code == 401
        course = client.post(
            "/api/v1/courses",
            headers=headers("admin"),
            json={
                "title": "Container deployment course",
                "description": "Exercise the deployed service and its infrastructure",
                "teacher_id": actors["professor"],
                "status": "ACTIVE",
            },
        )
        assert course.status_code == 201, course.text
        course_id = course.json()["id"]
        assert (
            client.post(
                f"/api/v1/courses/{course_id}/students/{actors['student']}",
                headers=headers("admin"),
            ).status_code
            == 201
        )
        today = datetime.now(UTC).date()
        assignment = client.post(
            "/api/v1/assignments",
            headers=headers("professor"),
            json={
                "course_id": course_id,
                "title": "Container tests",
                "description": "Check delivery",
                "attempts_limit": 3,
                "date_start": str(today - timedelta(days=1)),
                "date_end": str(today + timedelta(days=1)),
                "materials_url": "https://example.org/materials",
            },
        )
        assert assignment.status_code == 201, assignment.text
        payload = {
            "assignment_id": assignment.json()["id"],
            "revision": "a" * 40,
            "repository_url": "https://example.org/code",
        }
        student_headers = headers("student")
        submission = client.post("/api/v1/submissions", headers=student_headers, json=payload)
        assert submission.status_code == 201, submission.text
        result = submission.json()
        assert (
            client.post("/api/v1/submissions", headers=student_headers, json=payload).json()
            == result
        )
        body = json.dumps(
            {
                "event_id": str(uuid4()),
                "submission_id": result["id"],
                "run_id": result["run_id"],
                "status": "COMPLETED",
                "mark": 95,
                "verdict": "PASSED",
                "artifact_urls": ["https://example.org/report"],
            }
        ).encode()
        timestamp = str(int(time.time()))
        signature = hmac.new(
            hook_secret.encode(), timestamp.encode() + b"." + body, hashlib.sha256
        ).hexdigest()
        assert (
            client.post(
                "/api/v1/webhooks/checks",
                content=body,
                headers={
                    "Content-Type": "application/json",
                    "X-Signature": signature,
                    "X-Timestamp": timestamp,
                },
            ).status_code
            == 204
        )
        path = f"/api/v1/submissions/{result['id']}/artifacts"
        assert client.get(path, headers=headers("other")).status_code == 403
        assert client.get(path, headers=headers("student")).json() == ["https://example.org/report"]
        assert client.get(path, headers=headers("student")).status_code == 429

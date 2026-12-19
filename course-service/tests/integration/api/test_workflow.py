from datetime import timedelta

import pytest

from tests.support.workflow import (
    ROLES,
    request,
    setup_course,
    submit,
    verify_selection_and_final_grade,
)


@pytest.mark.parametrize("explicit", [True, False])
def test_selection_and_final_grade(scenario, explicit):
    verify_selection_and_final_grade(scenario, explicit)


def test_catalog_and_missing_attempt(scenario):
    client, now = scenario
    cid, aid = setup_course(client)
    assert request(client, "other", "GET", "courses").json()["data"] == []
    assert request(client, "student", "GET", f"courses/{cid}").status_code == 200
    assert request(client, "student", "GET", "assignments").json()["data"][0]["id"] == aid
    assert request(client, "student", "GET", f"assignments/{aid}").status_code == 200
    assert request(client, "professor", "GET", f"courses/{cid}/students").json() == [
        ROLES["student"]
    ]
    now[0] += timedelta(days=2)
    assert (
        request(
            client, "student", "GET", f"assignments/{aid}/students/{ROLES['student']}/selection"
        ).json()["status"]
        == "NOT_COMPLETED"
    )
    assert submit(client, aid).status_code == 409
    course = {
        "title": "Advanced backend design",
        "teacher_id": ROLES["professor"],
        "description": "A full semester of advanced backend design",
        "status": "ACTIVE",
    }
    assert request(client, "admin", "PUT", f"courses/{cid}", course).status_code == 200
    assert (
        request(
            client, "professor", "PATCH", f"courses/{cid}", {"title": "Advanced backend testing"}
        ).status_code
        == 200
    )
    assert (
        request(
            client, "professor", "PATCH", f"assignments/{aid}", {"title": "Storage"}
        ).status_code
        == 200
    )
    assert request(client, "professor", "DELETE", f"assignments/{aid}").status_code == 204
    assert (
        request(client, "admin", "DELETE", f"courses/{cid}/students/{ROLES['student']}").status_code
        == 204
    )
    assert request(client, "admin", "DELETE", f"courses/{cid}").status_code == 204

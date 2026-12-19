import uuid

from tests.support.workflow import complete, event, request, setup_course, submit


def test_retried_check_keeps_revision_and_attempt(scenario):
    client, now = scenario
    _, assignment_id = setup_course(client)
    attempt = submit(client, assignment_id).json()
    stale = {
        "event_id": str(uuid.uuid4()),
        "submission_id": attempt["id"],
        "run_id": attempt["run_id"],
        "status": "FAILED",
    }
    assert event(client, stale).status_code == 204
    retried = request(client, "student", "GET", "submissions/" + attempt["id"]).json()
    assert retried["revision"] == attempt["revision"]
    assert retried["run_id"] != attempt["run_id"]
    assert retried["status"] == "SUBMITTED"
    assert event(client, {**stale, "event_id": str(uuid.uuid4())}).status_code == 204
    complete(client, retried, 0)
    assert request(client, "student", "GET", "submissions").json()["pagination"]["total"] == 1

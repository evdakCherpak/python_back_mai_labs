from src.domain.policies import outcome


def test_pending_work_delays_automatic_selection():
    attempts = [
        {"id": "first", "status": "COMPLETED", "mark": 0, "created_at": "yesterday", "number": 1},
        {"id": "second", "status": "PROCESSING"},
    ]
    assert outcome(attempts, None, True)["status"] == "PENDING"
    assert outcome(attempts, "first", True)["submission_id"] == "first"


def test_failed_infrastructure_is_distinct_from_missing_work():
    assert outcome([{"status": "FAILED"}], None, True)["status"] == "REQUIRES_REVIEW"
    assert outcome([], None, True)["status"] == "NOT_COMPLETED"

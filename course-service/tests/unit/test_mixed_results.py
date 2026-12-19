from src.domain.policies import outcome


def test_completed_attempt_wins_when_another_check_exhausts_retries():
    attempts = [
        {"id": "graded", "status": "COMPLETED", "mark": 0, "number": 1, "created_at": "2026-10-11"},
        {"id": "broken", "status": "FAILED"},
    ]
    assert outcome(attempts, None, True) == {"status": "SELECTED", "submission_id": "graded"}

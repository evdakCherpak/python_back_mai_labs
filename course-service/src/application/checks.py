from datetime import datetime

from src.application.ports import Repository
from src.application.records import change, fetch, record
from src.domain.policies import require


async def schedule_check(repo: Repository, attempt: dict, now: datetime, sequence: int) -> dict:
    run = record({"submission_id": attempt["id"], "sequence": sequence, "status": "SUBMITTED"}, now)
    payload = {key: attempt[key] for key in ("repository_url", "revision", "assignment_id")}
    payload.update(submission_id=attempt["id"], run_id=run["id"])
    attempt = await change(
        repo, "submissions", attempt, {"run_id": run["id"], "status": "SUBMITTED"}, now
    )
    await repo.save("runs", run)
    await repo.save(
        "outbox", record({"topic": "code-checks.command", "payload": payload, "sent": False}, now)
    )
    return attempt


async def accept_result(repo: Repository, event: dict, now: datetime, max_runs: int) -> bool:
    receipts = await repo.find("inbox", id=event["event_id"])
    if receipts:
        require(
            receipts[0]["payload"] == event, 409, "EVENT_CONFLICT", "Event identifier already used"
        )
        return False
    attempt = await fetch(repo, "submissions", event["submission_id"])
    run = await fetch(repo, "runs", event["run_id"])
    require(
        run["submission_id"] == attempt["id"],
        409,
        "RUN_MISMATCH",
        "Check belongs to another submission",
    )
    state = event["status"]
    applied = attempt["run_id"] == run["id"] and run["status"] not in {"FAILED", "COMPLETED"}
    if applied:
        await change(
            repo,
            "runs",
            run,
            {
                "status": state,
                **(
                    {"artifact_urls": event["artifact_urls"]}
                    if state == "COMPLETED" and event.get("artifact_urls") is not None
                    else {}
                ),
            },
            now,
        )
        await change(repo, "submissions", attempt, {"status": state}, now)
        if state == "COMPLETED":
            require(
                event.get("mark") is not None and event.get("verdict") is not None,
                422,
                "RESULT_MISSING",
                "Completed check requires a mark and verdict",
            )
            review = record(
                {
                    "type": "auto",
                    "submission_id": attempt["id"],
                    "mark": event["mark"],
                    "feedback": event.get("feedback") or "",
                    "status": event["verdict"],
                },
                now,
            )
            await repo.save("reviews", review)
            await change(
                repo, "submissions", attempt, {"status": state, "mark": event["mark"]}, now
            )
        elif state == "FAILED" and run["sequence"] < max_runs:
            await schedule_check(repo, attempt, now, run["sequence"] + 1)
    await repo.save("inbox", {"id": event["event_id"], "payload": event})
    return applied

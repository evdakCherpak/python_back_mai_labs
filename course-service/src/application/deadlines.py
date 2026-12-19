from collections import defaultdict
from datetime import datetime

from src.application.ports import Repository, UnitOfWork
from src.application.records import record
from src.domain.policies import local_day, outcome


async def _finalize(
    repo: Repository, identity: dict, attempts: list[dict], selected: str | None, now: datetime
) -> tuple[dict, bool]:
    result = outcome(attempts, selected, closed=True)
    if result["status"] == "PENDING":
        return result, False
    await repo.save("outcomes", record({**identity, **result}, now))
    return result, True


async def resolve(repo: Repository, assignment: dict, student_id: str, now: datetime) -> dict:
    filters = {"assignment_id": assignment["id"], "student_id": student_id}
    final = await repo.find("outcomes", **filters)
    if final:
        return {key: final[0][key] for key in ("status", "submission_id")}
    closed = local_day(now) > assignment["date_end"]
    choices = await repo.find("selections", **filters)
    attempts = await repo.find("submissions", **filters)
    selected = choices[0]["submission_id"] if choices else None
    if not closed:
        return outcome(attempts, selected, closed=False)
    result, _ = await _finalize(repo, filters, attempts, selected, now)
    return result


async def finalize_due(database: UnitOfWork, now: datetime) -> int:
    async with database.transaction() as repo:
        today = local_day(now)
        due = [a for a in await repo.find("assignments") if a["date_end"] < today]
        if not due:
            return 0
        enrolled = defaultdict(list)
        for row in await repo.find("enrollments"):
            enrolled[row["course_id"]].append(row["student_id"])
        existing = {(r["assignment_id"], r["student_id"]) for r in await repo.find("outcomes")}
        choices = {
            (r["assignment_id"], r["student_id"]): r["submission_id"]
            for r in await repo.find("selections")
        }
        attempts = defaultdict(list)
        for row in await repo.find("submissions"):
            attempts[row["assignment_id"], row["student_id"]].append(row)
        finalized = 0
        for assignment in due:
            for student in enrolled[assignment["course_id"]]:
                key = (assignment["id"], student)
                if key in existing:
                    continue
                _, saved = await _finalize(
                    repo,
                    {"assignment_id": assignment["id"], "student_id": student},
                    attempts[key],
                    choices.get(key),
                    now,
                )
                finalized += saved
        return finalized

from collections import defaultdict
from datetime import datetime

from src.application.ports import Repository, UnitOfWork
from src.application.records import record
from src.domain.policies import local_day, outcome


async def resolve(repo: Repository, assignment: dict, student_id: str, now: datetime) -> dict:
    filters = {"assignment_id": assignment["id"], "student_id": student_id}
    final = await repo.find("outcomes", **filters)
    if final:
        return {key: final[0][key] for key in ("status", "submission_id")}
    closed = local_day(now) > assignment["date_end"]
    choices = await repo.find("selections", **filters)
    attempts = await repo.find("submissions", **filters)
    result = outcome(attempts, choices[0]["submission_id"] if choices else None, closed)
    if closed and result["status"] != "PENDING":
        await repo.save("outcomes", record({**filters, **result}, now))
    return result


async def finalize_due(database: UnitOfWork, now: datetime) -> int:
    async with database.transaction() as repo:
        due = [a for a in await repo.find("assignments") if a["date_end"] < local_day(now)]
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
                result = outcome(attempts[key], choices.get(key), True)
                if result["status"] != "PENDING":
                    await repo.save(
                        "outcomes",
                        record({**result, "assignment_id": key[0], "student_id": student}, now),
                    )
                    finalized += 1
        return finalized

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
        assignments = await repo.find("assignments")
        enrollments = await repo.find("enrollments")
        existing = {(row["assignment_id"], row["student_id"]) for row in await repo.find("outcomes")}
        finalized = 0
        for assignment in assignments:
            if assignment["date_end"] >= local_day(now):
                continue
            for enrollment in enrollments:
                student = enrollment["student_id"]
                if enrollment["course_id"] != assignment["course_id"] or (assignment["id"], student) in existing:
                    continue
                result = await resolve(repo, assignment, student, now)
                finalized += result["status"] != "PENDING"
        return finalized

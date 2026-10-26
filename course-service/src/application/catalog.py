from datetime import datetime

from src.application.ports import Repository
from src.application.records import change, fetch, record
from src.domain.policies import Actor, require


class Catalog:
    def __init__(self, repo: Repository, actor: Actor, now: datetime):
        self.repo = repo
        self.actor = actor
        self.now = now

    def manages(self, course: dict) -> bool:
        return self.actor.role == "admin" or (
            self.actor.role == "professor" and course["teacher_id"] == self.actor.id
        )

    async def visible_courses(self) -> list[dict]:
        courses = await self.repo.find("courses")
        if self.actor.role != "student":
            return [course for course in courses if self.manages(course)]
        enrollments = await self.repo.find("enrollments", student_id=self.actor.id)
        ids = {e["course_id"] for e in enrollments}
        return [c for c in courses if c["id"] in ids and c["status"] != "DRAFT"]

    async def course(self, id: str, manage: bool = False) -> dict:
        course = await fetch(self.repo, "courses", id)
        if self.manages(course):
            return course
        self.actor.authorize(
            not manage and self.actor.role == "student" and course["status"] != "DRAFT"
        )
        enrollment = await self.repo.find("enrollments", course_id=id, student_id=self.actor.id)
        self.actor.authorize(bool(enrollment))
        return course

    async def create_course(self, values: dict) -> dict:
        self.actor.authorize(self.actor.role == "admin")
        row = record(values, self.now)
        await self.repo.save("courses", row)
        return row

    async def update_course(self, id: str, values: dict, replace: bool = False) -> dict:
        course = await self.course(id, manage=True)
        self.actor.authorize(
            self.actor.role == "admin" or (not replace and "teacher_id" not in values)
        )
        return await change(self.repo, "courses", course, values, self.now)

    async def delete_course(self, id: str):
        self.actor.authorize(self.actor.role == "admin")
        await self.course(id)
        assignments = await self.repo.find("assignments", course_id=id)
        require(
            not assignments, 409, "COURSE_IN_USE", "Remove assignments before deleting the course"
        )
        for enrollment in await self.repo.find("enrollments", course_id=id):
            await self.repo.delete("enrollments", enrollment["id"])
        await self.repo.delete("courses", id)

    async def students(self, id: str) -> list[str]:
        await self.course(id, manage=True)
        return [e["student_id"] for e in await self.repo.find("enrollments", course_id=id)]

    async def enroll(self, id: str, student: str, remove: bool):
        self.actor.authorize(self.actor.role == "admin")
        await self.course(id)
        rows = await self.repo.find("enrollments", course_id=id, student_id=student)
        if remove:
            require(bool(rows), 404, "NOT_ENROLLED", "Enrollment not found")
            await self.repo.delete("enrollments", rows[0]["id"])
        elif not rows:
            await self.repo.save(
                "enrollments", record({"course_id": id, "student_id": student}, self.now)
            )

    async def assignment(self, id: str, manage: bool = False) -> dict:
        row = await fetch(self.repo, "assignments", id)
        await self.course(row["course_id"], manage)
        return row

    async def assignments(self, course_id: str | None = None) -> list[dict]:
        visible = {c["id"] for c in await self.visible_courses()}
        rows = await self.repo.find(
            "assignments", **({"course_id": course_id} if course_id else {})
        )
        return [a for a in rows if a["course_id"] in visible]

    async def write_assignment(self, values: dict, id: str | None = None) -> dict:
        self.actor.authorize(self.actor.role == "professor")
        row = await self.assignment(id, True) if id else record(values, self.now)
        await self.course(row["course_id"], manage=True)
        merged = {**row, **values}
        require(
            all(v is not None for v in merged.values()),
            422,
            "INVALID_FIELD",
            "Field cannot be null",
        )
        require(
            merged["date_start"] <= merged["date_end"],
            422,
            "DATE_RANGE",
            "Invalid assignment dates",
        )
        if id and await self.repo.find("submissions", assignment_id=id):
            require(
                not ({"date_start", "date_end", "attempts_limit"} & values.keys()),
                409,
                "ASSIGNMENT_IN_USE",
                "Submission rules are locked after the first attempt",
            )
        return await change(self.repo, "assignments", row, values, self.now)

    async def delete_assignment(self, id: str):
        self.actor.authorize(self.actor.role == "professor")
        await self.assignment(id, True)
        require(
            not await self.repo.find("submissions", assignment_id=id),
            409,
            "ASSIGNMENT_IN_USE",
            "Assignment has submissions",
        )
        await self.repo.delete("assignments", id)

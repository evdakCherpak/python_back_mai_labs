from src.application.catalog import Catalog
from src.application.checks import schedule_check
from src.application.deadlines import resolve
from src.application.records import change, fetch, record
from src.domain.policies import local_day, require


class Submissions:
    def __init__(self, catalog: Catalog):
        self.catalog = catalog
        self.repo = catalog.repo
        self.actor = catalog.actor
        self.now = catalog.now

    async def get(self, id: str) -> dict:
        row = await fetch(self.repo, "submissions", id)
        await self.catalog.assignment(row["assignment_id"])
        self.actor.authorize(self.actor.role != "student" or row["student_id"] == self.actor.id)
        return row

    async def visible_attempts(self, assignment_id: str | None) -> list[dict]:
        visible = {a["id"] for a in await self.catalog.assignments()}
        filters = {"student_id": self.actor.id} if self.actor.role == "student" else {}
        if assignment_id:
            filters["assignment_id"] = assignment_id
        return [
            s
            for s in await self.repo.find("submissions", **filters)
            if s["assignment_id"] in visible
        ]

    async def submit(self, values: dict) -> dict:
        self.actor.authorize(self.actor.role == "student")
        assignment = await self.catalog.assignment(values["assignment_id"])
        course = await self.catalog.course(assignment["course_id"])
        require(
            course["status"] == "ACTIVE"
            and assignment["date_start"] <= local_day(self.now) <= assignment["date_end"],
            409,
            "SUBMISSIONS_CLOSED",
            "Submissions are closed",
        )
        attempts = await self.repo.find(
            "submissions", assignment_id=assignment["id"], student_id=self.actor.id
        )
        require(
            len(attempts) < assignment["attempts_limit"],
            409,
            "ATTEMPT_LIMIT",
            "Attempt limit reached",
        )
        attempt = record(
            {
                **values,
                "student_id": self.actor.id,
                "status": "SUBMITTED",
                "number": len(attempts) + 1,
                "mark": None,
            },
            self.now,
        )
        return await schedule_check(self.repo, attempt, self.now, 1)

    async def selection(self, assignment_id: str, student_id: str) -> dict:
        assignment = await self.catalog.assignment(assignment_id)
        self.actor.authorize(self.actor.role != "student" or student_id == self.actor.id)
        enrolled = await self.repo.find(
            "enrollments", course_id=assignment["course_id"], student_id=student_id
        )
        require(bool(enrolled), 404, "NOT_ENROLLED", "Enrollment not found")
        return await resolve(self.repo, assignment, student_id, self.now)

    async def choose(self, assignment_id: str, submission_id: str) -> dict:
        self.actor.authorize(self.actor.role == "student")
        assignment = await self.catalog.assignment(assignment_id)
        require(
            local_day(self.now) <= assignment["date_end"],
            409,
            "DEADLINE_PASSED",
            "Selection is closed",
        )
        attempt = await self.get(submission_id)
        require(
            attempt["assignment_id"] == assignment_id and attempt["status"] == "COMPLETED",
            409,
            "INVALID_SELECTION",
            "Select a completed attempt for this assignment",
        )
        filters = {"assignment_id": assignment_id, "student_id": self.actor.id}
        previous = await self.repo.find("selections", **filters)
        row = previous[0] if previous else record(filters, self.now)
        await change(self.repo, "selections", row, {"submission_id": submission_id}, self.now)
        return {"status": "SELECTED", "submission_id": submission_id}

    async def reported_artifacts(self, id: str) -> list[str] | None:
        attempt = await self.get(id)
        run = await fetch(self.repo, "runs", attempt["run_id"])
        return run.get("artifact_urls")

    async def reviews(self, id: str) -> list[dict]:
        await self.get(id)
        return sorted(await self.repo.find("reviews", submission_id=id), key=lambda r: r["type"])

    async def grade(self, id: str, values: dict, update: bool) -> dict:
        self.actor.authorize(self.actor.role == "professor")
        attempt = await self.get(id)
        assignment = await self.catalog.assignment(attempt["assignment_id"], True)
        require(
            local_day(self.now) > assignment["date_end"],
            409,
            "DEADLINE_OPEN",
            "Grading opens after the deadline",
        )
        selection = await self.selection(assignment["id"], attempt["student_id"])
        require(
            selection["submission_id"] == id,
            409,
            "NOT_SELECTED",
            "Only the selected attempt can be graded",
        )
        rows = await self.repo.find("reviews", submission_id=id, type="manual")
        require(
            bool(rows) == update,
            404 if update else 409,
            "REVIEW_STATE",
            "Manual review is missing or already exists",
        )
        row = rows[0] if rows else record({"submission_id": id, "type": "manual"}, self.now)
        return await change(self.repo, "reviews", row, values, self.now)

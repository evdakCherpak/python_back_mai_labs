from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo


class ServiceError(Exception):
    def __init__(self, status: int, code: str, message: str):
        super().__init__(message)
        self.status = status
        self.code = code


def require(condition: bool, status: int, code: str, message: str) -> None:
    if not condition:
        raise ServiceError(status, code, message)


@dataclass(frozen=True)
class Actor:
    id: str
    role: str

    def authorize(self, allowed: bool) -> None:
        require(allowed, 403, "ACCESS_DENIED", "Access denied")


def local_day(now: datetime) -> str:
    return now.astimezone(ZoneInfo("Europe/Moscow")).date().isoformat()


def outcome(attempts: list[dict], selected: str | None, closed: bool) -> dict:
    winner = selected
    if winner:
        status = "SELECTED"
    elif not closed:
        status = "OPEN"
    elif not attempts:
        status = "NOT_COMPLETED"
    elif any(a["status"] in {"PROCESSING", "SUBMITTED"} for a in attempts):
        status = "PENDING"
    elif any(a["status"] == "FAILED" for a in attempts):
        status = "REQUIRES_REVIEW"
    else:
        best = max(attempts, key=lambda a: (a["mark"], a["created_at"], a["number"]))
        status, winner = "SELECTED", best["id"]
    return {"status": status, "submission_id": winner}

from __future__ import annotations

from datetime import date
from enum import Enum
from typing import Annotated
from uuid import UUID

from pydantic import AnyUrl, AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl


class CourseStatus(Enum):
    DRAFT = "DRAFT"
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"


class CourseCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    title: Annotated[str, Field(min_length=15, max_length=255)]
    description: Annotated[str, Field(min_length=32, max_length=4096)]
    teacher_id: UUID
    status: CourseStatus


class Course(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    title: Annotated[str, Field(min_length=15, max_length=255)]
    description: Annotated[str, Field(min_length=32, max_length=4096)]
    teacher_id: UUID
    status: CourseStatus
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime


class AssignmentCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    course_id: UUID
    title: Annotated[str, Field(min_length=1)]
    description: str
    attempts_limit: Annotated[int, Field(ge=3, le=10)]
    date_start: date
    date_end: date
    materials_url: AnyUrl


class Assignment(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    course_id: UUID
    title: Annotated[str, Field(min_length=1)]
    description: str
    attempts_limit: Annotated[int, Field(ge=3, le=10)]
    date_start: date
    date_end: date
    materials_url: AnyUrl
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime


class SubmissionCreate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    assignment_id: UUID
    repository_url: AnyUrl
    revision: Annotated[str, Field(pattern=r"^[a-f0-9]{40}$")]


class SubmissionStatus(Enum):
    SUBMITTED = "SUBMITTED"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Submission(BaseModel):
    run_id: UUID
    model_config = ConfigDict(
        extra="ignore",
    )
    assignment_id: UUID
    repository_url: AnyUrl
    revision: Annotated[str, Field(pattern=r"^[a-f0-9]{40}$")]
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime
    student_id: UUID
    status: SubmissionStatus


class CoursePatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    title: Annotated[str, Field(min_length=15, max_length=255)] | None = None
    description: Annotated[str, Field(min_length=32, max_length=4096)] | None = None
    teacher_id: UUID | None = None
    status: CourseStatus | None = None


class AssignmentPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    title: Annotated[str, Field(min_length=1)] | None = None
    description: str | None = None
    attempts_limit: Annotated[int, Field(ge=3, le=10)] | None = None
    date_start: date | None = None
    date_end: date | None = None
    materials_url: AnyUrl | None = None


class VerdictStatus(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class ReviewInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    mark: Annotated[float, Field(ge=0.0, le=100.0)]
    feedback: str
    status: VerdictStatus


class ReviewPatch(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    mark: Annotated[float, Field(ge=0.0, le=100.0)] | None = None
    feedback: str | None = None
    status: VerdictStatus | None = None


class ReviewType(Enum):
    AUTO = "auto"
    MANUAL = "manual"


class Review(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    mark: Annotated[float, Field(ge=0.0, le=100.0)]
    feedback: str
    status: VerdictStatus
    id: UUID
    submission_id: UUID
    type: ReviewType
    created_at: AwareDatetime
    updated_at: AwareDatetime


class SelectionInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    submission_id: UUID


class SelectionStatus(Enum):
    OPEN = "OPEN"
    SELECTED = "SELECTED"
    PENDING = "PENDING"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    NOT_COMPLETED = "NOT_COMPLETED"


class Selection(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    status: SelectionStatus
    submission_id: UUID | None


class CheckStatus(Enum):
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Verdict(Enum):
    PASSED = "PASSED"
    FAILED = "FAILED"


class CheckEvent(BaseModel):
    artifact_urls: list[HttpUrl] | None = None
    model_config = ConfigDict(
        extra="forbid",
    )
    event_id: UUID
    submission_id: UUID
    run_id: UUID
    status: CheckStatus
    mark: Annotated[float, Field(ge=0.0, le=100.0)] | None = None
    feedback: str | None = None
    verdict: Verdict | None = None


class Error(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    code: str
    message: str
    status: int
    path: str
    request_id: UUID


class Page(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    limit: int
    offset: int
    total: int


class CourseList(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    data: list[Course]
    pagination: Page


class AssignmentList(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    data: list[Assignment]
    pagination: Page


class SubmissionList(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )
    data: list[Submission]
    pagination: Page


class Sort(Enum):
    CREATED_AT_ASC = "created_at:asc"
    CREATED_AT_DESC = "created_at:desc"

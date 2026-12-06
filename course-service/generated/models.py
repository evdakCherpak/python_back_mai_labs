
from __future__ import annotations

from datetime import date
from enum import Enum
from typing import List, Optional
from uuid import UUID

from pydantic import AnyUrl, AwareDatetime, BaseModel, ConfigDict, confloat, conint, constr


class Status(Enum):
    DRAFT = 'DRAFT'
    ACTIVE = 'ACTIVE'
    CLOSED = 'CLOSED'


class CourseCreate(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    title: constr(min_length=15, max_length=255)
    description: constr(min_length=32, max_length=4096)
    teacher_id: UUID
    status: Status


class Course(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    title: constr(min_length=15, max_length=255)
    description: constr(min_length=32, max_length=4096)
    teacher_id: UUID
    status: Status
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime


class AssignmentCreate(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    course_id: UUID
    title: constr(min_length=1)
    description: str
    attempts_limit: conint(ge=3, le=10)
    date_start: date
    date_end: date
    materials_url: AnyUrl


class Assignment(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    course_id: UUID
    title: constr(min_length=1)
    description: str
    attempts_limit: conint(ge=3, le=10)
    date_start: date
    date_end: date
    materials_url: AnyUrl
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime


class SubmissionCreate(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    assignment_id: UUID
    repository_url: AnyUrl
    revision: constr(pattern=r'^[a-f0-9]{40}$')


class Status2(Enum):
    SUBMITTED = 'SUBMITTED'
    PROCESSING = 'PROCESSING'
    COMPLETED = 'COMPLETED'
    FAILED = 'FAILED'


class Submission(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    assignment_id: UUID
    repository_url: AnyUrl
    revision: constr(pattern=r'^[a-f0-9]{40}$')
    id: UUID
    created_at: AwareDatetime
    updated_at: AwareDatetime
    student_id: UUID
    status: Status2
    run_id: UUID


class Status3(Enum):
    DRAFT = 'DRAFT'
    ACTIVE = 'ACTIVE'
    CLOSED = 'CLOSED'


class CoursePatch(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    title: Optional[constr(min_length=15, max_length=255)] = None
    description: Optional[constr(min_length=32, max_length=4096)] = None
    teacher_id: Optional[UUID] = None
    status: Optional[Status3] = None


class AssignmentPatch(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    title: Optional[constr(min_length=1)] = None
    description: Optional[str] = None
    attempts_limit: Optional[conint(ge=3, le=10)] = None
    date_start: Optional[date] = None
    date_end: Optional[date] = None
    materials_url: Optional[AnyUrl] = None


class Status4(Enum):
    PASSED = 'PASSED'
    FAILED = 'FAILED'


class ReviewInput(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    mark: confloat(ge=0.0, le=100.0)
    feedback: str
    status: Status4


class ReviewPatch(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    mark: Optional[confloat(ge=0.0, le=100.0)] = None
    feedback: Optional[str] = None
    status: Optional[Status4] = None


class Type(Enum):
    auto = 'auto'
    manual = 'manual'


class Review(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    mark: confloat(ge=0.0, le=100.0)
    feedback: str
    status: Status4
    id: UUID
    submission_id: UUID
    type: Type
    created_at: AwareDatetime
    updated_at: AwareDatetime


class SelectionInput(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    submission_id: UUID


class Status7(Enum):
    OPEN = 'OPEN'
    SELECTED = 'SELECTED'
    PENDING = 'PENDING'
    REQUIRES_REVIEW = 'REQUIRES_REVIEW'
    NOT_COMPLETED = 'NOT_COMPLETED'


class Selection(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    status: Status7
    submission_id: UUID


class Status8(Enum):
    PROCESSING = 'PROCESSING'
    COMPLETED = 'COMPLETED'
    FAILED = 'FAILED'


class Verdict(Enum):
    PASSED = 'PASSED'
    FAILED = 'FAILED'


class CheckEvent(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    event_id: UUID
    submission_id: UUID
    run_id: UUID
    status: Status8
    mark: Optional[confloat(ge=0.0, le=100.0)] = None
    feedback: Optional[str] = None
    verdict: Optional[Verdict] = None
    artifact_urls: Optional[List[AnyUrl]] = None


class Error(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    code: str
    message: str
    status: int
    path: str
    request_id: UUID


class Page(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    limit: int
    offset: int
    total: int


class CourseList(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    data: List[Course]
    pagination: Page


class AssignmentList(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    data: List[Assignment]
    pagination: Page


class SubmissionList(BaseModel):
    model_config = ConfigDict(
        extra='forbid',
    )
    data: List[Submission]
    pagination: Page


class Sort(Enum):
    created_at_asc = 'created_at:asc'
    created_at_desc = 'created_at:desc'

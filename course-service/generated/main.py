
from __future__ import annotations

from typing import List, Optional, Union
from uuid import UUID

from fastapi import FastAPI, Header
from pydantic import AnyUrl, conint

from .models import (
    Assignment,
    AssignmentCreate,
    AssignmentList,
    AssignmentPatch,
    CheckEvent,
    Course,
    CourseCreate,
    CourseList,
    CoursePatch,
    Error,
    Review,
    ReviewInput,
    ReviewPatch,
    Selection,
    SelectionInput,
    Sort,
    Submission,
    SubmissionCreate,
    SubmissionList,
)

app = FastAPI(
    title='Course service',
    version='1.0.0',
)


@app.get(
    '/api/v1/assignments',
    response_model=AssignmentList,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def list_assignment(
    limit: Optional[conint(ge=1, le=100)] = 10,
    offset: Optional[conint(ge=0)] = 0,
    sort: Optional[Sort] = None,
    course_id: Optional[UUID] = None,
) -> Union[AssignmentList, Error]:
    pass


@app.post(
    '/api/v1/assignments',
    response_model=Assignment,
    status_code=201,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def create_assignment(
    idempotency__key: UUID = Header(..., alias='Idempotency-Key'), body: AssignmentCreate = ...
) -> Union[Assignment, Error]:
    pass


@app.get(
    '/api/v1/assignments/{id}',
    response_model=Assignment,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def get_assignment(id: UUID) -> Union[Assignment, Error]:
    pass


@app.patch(
    '/api/v1/assignments/{id}',
    response_model=Assignment,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def update_assignment(id: UUID, body: AssignmentPatch = ...) -> Union[Assignment, Error]:
    pass


@app.delete(
    '/api/v1/assignments/{id}',
    response_model=None,
    status_code=204,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def delete_assignment(id: UUID) -> Optional[Error]:
    pass


@app.put(
    '/api/v1/assignments/{id}/my-selection',
    response_model=Selection,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def choose_submission(id: UUID, body: SelectionInput = ...) -> Union[Selection, Error]:
    pass


@app.get(
    '/api/v1/assignments/{id}/students/{student_id}/selection',
    response_model=Selection,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def get_selection(id: UUID, student_id: UUID = ...) -> Union[Selection, Error]:
    pass


@app.get(
    '/api/v1/courses',
    response_model=CourseList,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def list_course(
    limit: Optional[conint(ge=1, le=100)] = 10,
    offset: Optional[conint(ge=0)] = 0,
    sort: Optional[Sort] = None,
) -> Union[CourseList, Error]:
    pass


@app.post(
    '/api/v1/courses',
    response_model=Course,
    status_code=201,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def create_course(
    idempotency__key: UUID = Header(..., alias='Idempotency-Key'), body: CourseCreate = ...
) -> Union[Course, Error]:
    pass


@app.get(
    '/api/v1/courses/{id}',
    response_model=Course,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def get_course(id: UUID) -> Union[Course, Error]:
    pass


@app.patch(
    '/api/v1/courses/{id}',
    response_model=Course,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def update_course(id: UUID, body: CoursePatch = ...) -> Union[Course, Error]:
    pass


@app.delete(
    '/api/v1/courses/{id}',
    response_model=None,
    status_code=204,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def delete_course(id: UUID) -> Optional[Error]:
    pass


@app.put(
    '/api/v1/courses/{id}',
    response_model=Course,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def replace_course(id: UUID, body: CourseCreate = ...) -> Union[Course, Error]:
    pass


@app.get(
    '/api/v1/courses/{id}/students',
    response_model=List[UUID],
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def list_students(id: UUID) -> Union[List[UUID], Error]:
    pass


@app.post(
    '/api/v1/courses/{id}/students/{student_id}',
    response_model=None,
    status_code=201,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def enroll_student(
    id: UUID, student_id: UUID = ..., idempotency__key: UUID = Header(..., alias='Idempotency-Key')
) -> Optional[Error]:
    pass


@app.delete(
    '/api/v1/courses/{id}/students/{student_id}',
    response_model=None,
    status_code=204,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def remove_student(id: UUID, student_id: UUID = ...) -> Optional[Error]:
    pass


@app.get(
    '/api/v1/submissions',
    response_model=SubmissionList,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def list_submission(
    limit: Optional[conint(ge=1, le=100)] = 10,
    offset: Optional[conint(ge=0)] = 0,
    sort: Optional[Sort] = None,
    assignment_id: Optional[UUID] = None,
) -> Union[SubmissionList, Error]:
    pass


@app.post(
    '/api/v1/submissions',
    response_model=Submission,
    status_code=201,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def create_submission(
    idempotency__key: UUID = Header(..., alias='Idempotency-Key'), body: SubmissionCreate = ...
) -> Union[Submission, Error]:
    pass


@app.get(
    '/api/v1/submissions/{id}',
    response_model=Submission,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def get_submission(id: UUID) -> Union[Submission, Error]:
    pass


@app.get(
    '/api/v1/submissions/{id}/artifacts',
    response_model=List[AnyUrl],
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def get_artifacts(id: UUID) -> Union[List[AnyUrl], Error]:
    pass


@app.post(
    '/api/v1/submissions/{id}/review',
    response_model=Review,
    status_code=201,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def post_review(
    id: UUID, idempotency__key: UUID = Header(..., alias='Idempotency-Key'), body: ReviewInput = ...
) -> Union[Review, Error]:
    pass


@app.patch(
    '/api/v1/submissions/{id}/review',
    response_model=Review,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def patch_review(id: UUID, body: ReviewPatch = ...) -> Union[Review, Error]:
    pass


@app.get(
    '/api/v1/submissions/{id}/review',
    response_model=List[Review],
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def get_review(id: UUID) -> Union[List[Review], Error]:
    pass


@app.post(
    '/api/v1/webhooks/checks',
    response_model=None,
    status_code=204,
    responses={
        '401': {'model': Error},
        '403': {'model': Error},
        '404': {'model': Error},
        '409': {'model': Error},
        '422': {'model': Error},
        '503': {'model': Error},
    },
)
def check_result(
    x__signature: str = Header(..., alias='X-Signature'),
    x__timestamp: str = Header(..., alias='X-Timestamp'),
    body: CheckEvent = ...,
) -> Optional[Error]:
    pass

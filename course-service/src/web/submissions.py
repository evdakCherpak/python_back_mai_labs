from uuid import UUID

from fastapi import APIRouter, Depends, Request

from src.application.idempotency import once
from src.web import schemas as model
from src.web.dependencies import AttemptsDep, Key, PageDep
from src.web.security import actor

router = APIRouter(prefix="/api/v1", tags=["Submissions"])


@router.post("/submissions", response_model=model.Submission, status_code=201)
async def submit(body: model.SubmissionCreate, service: AttemptsDep, key: Key):
    values = body.model_dump(mode="json")
    return await once(service.catalog, key, "submit", values, lambda: service.submit(values))


@router.get("/submissions", response_model=model.SubmissionList)
async def submissions(service: AttemptsDep, page: PageDep, assignment_id: UUID | None = None):
    return page.page(await service.visible_attempts(str(assignment_id) if assignment_id else None))


@router.get("/submissions/{id}", response_model=model.Submission)
async def submission(id: UUID, service: AttemptsDep):
    return await service.get(str(id))


@router.put("/assignments/{id}/my-selection", response_model=model.Selection)
async def choose(id: UUID, body: model.SelectionInput, service: AttemptsDep):
    return await service.choose(str(id), str(body.submission_id))


@router.get("/assignments/{id}/students/{student_id}/selection", response_model=model.Selection)
async def selection(id: UUID, student_id: UUID, service: AttemptsDep):
    return await service.selection(str(id), str(student_id))


@router.get("/submissions/{id}/review", response_model=list[model.Review])
async def reviews(id: UUID, service: AttemptsDep):
    return await service.reviews(str(id))


@router.post("/submissions/{id}/review", status_code=201, response_model=model.Review)
async def grade(id: UUID, body: model.ReviewInput, service: AttemptsDep, key: Key):
    values = body.model_dump(mode="json")
    return await once(
        service.catalog, key, f"grade/{id}", values, lambda: service.grade(str(id), values, False)
    )


@router.patch("/submissions/{id}/review", response_model=model.Review)
async def amend_grade(id: UUID, body: model.ReviewPatch, service: AttemptsDep):
    return await service.grade(str(id), body.model_dump(mode="json", exclude_unset=True), True)


@router.get("/submissions/{id}/artifacts", response_model=list[str])
async def artifacts(id: UUID, request: Request, principal=Depends(actor)):
    from src.application.catalog import Catalog
    from src.application.submissions import Submissions

    state = request.app.state
    async with state.database.transaction() as repo:
        await Submissions(Catalog(repo, principal, state.clock())).get(str(id))
    return await state.artifacts.links(str(id))

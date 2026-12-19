from uuid import UUID

from fastapi import APIRouter, Response

from src.application.idempotency import once
from src.web import schemas as model
from src.web.dependencies import CatalogDep, Key
from src.web.pagination import PageDep

router = APIRouter(prefix="/api/v1", tags=["Catalog"])


@router.post("/courses", response_model=model.Course, status_code=201)
async def create_course(body: model.CourseCreate, service: CatalogDep, key: Key):
    values = body.model_dump(mode="json")
    return await once(service, key, "create_course", values, lambda: service.create_course(values))


@router.get("/courses", response_model=model.CourseList)
async def courses(service: CatalogDep, page: PageDep):
    return page.page(await service.visible_courses())


@router.get("/courses/{id}", response_model=model.Course)
async def course(id: UUID, service: CatalogDep):
    return await service.course(str(id))


@router.patch("/courses/{id}", response_model=model.Course)
async def edit_course(id: UUID, body: model.CoursePatch, service: CatalogDep):
    return await service.update_course(str(id), body.model_dump(mode="json", exclude_unset=True))


@router.put("/courses/{id}", response_model=model.Course)
async def replace_course(id: UUID, body: model.CourseCreate, service: CatalogDep):
    return await service.update_course(str(id), body.model_dump(mode="json"), True)


@router.delete("/courses/{id}", status_code=204)
async def delete_course(id: UUID, service: CatalogDep):
    await service.delete_course(str(id))
    return Response(status_code=204)


@router.get("/courses/{id}/students", response_model=list[UUID])
async def students(id: UUID, service: CatalogDep):
    return await service.students(str(id))


@router.post("/courses/{id}/students/{student_id}", status_code=201)
async def enroll(id: UUID, student_id: UUID, service: CatalogDep, key: Key):
    await once(
        service,
        key,
        "enroll",
        {"course_id": str(id), "student_id": str(student_id)},
        lambda: service.enroll(str(id), str(student_id), False),
    )
    return Response(status_code=201)


@router.delete("/courses/{id}/students/{student_id}", status_code=204)
async def remove(id: UUID, student_id: UUID, service: CatalogDep):
    await service.enroll(str(id), str(student_id), True)
    return Response(status_code=204)


@router.post("/assignments", response_model=model.Assignment, status_code=201)
async def create_assignment(body: model.AssignmentCreate, service: CatalogDep, key: Key):
    values = body.model_dump(mode="json")
    return await once(
        service, key, "create_assignment", values, lambda: service.write_assignment(values)
    )


@router.get("/assignments", response_model=model.AssignmentList)
async def assignments(service: CatalogDep, page: PageDep, course_id: UUID | None = None):
    return page.page(await service.assignments(str(course_id) if course_id else None))


@router.get("/assignments/{id}", response_model=model.Assignment)
async def assignment(id: UUID, service: CatalogDep):
    return await service.assignment(str(id))


@router.patch("/assignments/{id}", response_model=model.Assignment)
async def edit_assignment(id: UUID, body: model.AssignmentPatch, service: CatalogDep):
    return await service.write_assignment(body.model_dump(mode="json", exclude_unset=True), str(id))


@router.delete("/assignments/{id}", status_code=204)
async def delete_assignment(id: UUID, service: CatalogDep):
    await service.delete_assignment(str(id))
    return Response(status_code=204)

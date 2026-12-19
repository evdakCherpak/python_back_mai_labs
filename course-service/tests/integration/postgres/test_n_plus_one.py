from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from src.infrastructure.postgres.models import Assignment, Course


async def test_three_courses_load_assignments_in_two_queries(database_url):
    url = database_url
    engine = create_async_engine(url)
    sessions = async_sessionmaker(engine)
    statements = []

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def count(connection, cursor, statement, parameters, context, many):
        if statement.lstrip().startswith("SELECT"):
            statements.append(statement)

    ids = [str(uuid4()) for _ in range(3)]
    try:
        async with sessions() as session:
            now = datetime.now(UTC)
            for identifier in ids:
                course = Course(
                    id=identifier,
                    title="Course for query experiment",
                    description="Testing query counts in an isolated transaction",
                    teacher_id=str(uuid4()),
                    status="ACTIVE",
                    created_at=now,
                    updated_at=now,
                )
                course.assignments = [
                    Assignment(
                        id=str(uuid4()),
                        title="Query counting",
                        description="Load related data",
                        attempts_limit=3,
                        date_start=now.date(),
                        date_end=now.date(),
                        materials_url="https://example.org",
                        created_at=now,
                        updated_at=now,
                    )
                ]
                session.add(course)
            await session.flush()
            session.expunge_all()
            query = select(Course).where(Course.id.in_(ids))
            statements.clear()
            for course in (await session.scalars(query)).all():
                await session.scalars(select(Assignment).where(Assignment.course_id == course.id))
            assert len(statements) == 4
            statements.clear()
            courses = (await session.scalars(query.options(selectinload(Course.assignments)))).all()
            assert sum(len(c.assignments) for c in courses) == 3
            assert len(statements) == 2
    finally:
        await engine.dispose()

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.ext.asyncio import AsyncAttrs
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(AsyncAttrs, DeclarativeBase):
    pass


class Entity(Base):
    __abstract__ = True
    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Course(Entity):
    __tablename__ = "courses"
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(String(4096))
    teacher_id: Mapped[str] = mapped_column(UUID(as_uuid=False), index=True)
    status: Mapped[str]
    assignments: Mapped[list["Assignment"]] = relationship(back_populates="course", lazy="raise")


class Assignment(Entity):
    __tablename__ = "assignments"
    __table_args__ = (
        CheckConstraint("attempts_limit BETWEEN 3 AND 10"),
        CheckConstraint("date_end >= date_start"),
    )
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id"), index=True)
    title: Mapped[str]
    description: Mapped[str]
    materials_url: Mapped[str]
    attempts_limit: Mapped[int]
    date_start: Mapped[date]
    date_end: Mapped[date]
    course: Mapped[Course] = relationship(back_populates="assignments", lazy="raise")


class Enrollment(Entity):
    __tablename__ = "enrollments"
    __table_args__ = (UniqueConstraint("course_id", "student_id"),)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    student_id: Mapped[str] = mapped_column(UUID(as_uuid=False), index=True)


class Submission(Entity):
    __tablename__ = "submissions"
    __table_args__ = (UniqueConstraint("assignment_id", "student_id", "number"),)
    assignment_id: Mapped[str] = mapped_column(ForeignKey("assignments.id"), index=True)
    student_id: Mapped[str] = mapped_column(UUID(as_uuid=False), index=True)
    repository_url: Mapped[str]
    revision: Mapped[str] = mapped_column(String(40))
    number: Mapped[int]
    run_id: Mapped[str] = mapped_column(UUID(as_uuid=False))
    status: Mapped[str]
    mark: Mapped[float | None]


class CheckRun(Entity):
    __tablename__ = "runs"
    submission_id: Mapped[str] = mapped_column(ForeignKey("submissions.id"), index=True)
    artifact_urls: Mapped[list[str] | None] = mapped_column(JSONB)
    sequence: Mapped[int]
    status: Mapped[str]


class Review(Entity):
    __tablename__ = "reviews"
    __table_args__ = (
        UniqueConstraint("submission_id", "type"),
        CheckConstraint("mark BETWEEN 0 AND 100"),
    )
    submission_id: Mapped[str] = mapped_column(ForeignKey("submissions.id"))
    type: Mapped[str]
    mark: Mapped[float]
    feedback: Mapped[str]
    status: Mapped[str]


class Selection(Entity):
    __tablename__ = "selections"
    __table_args__ = (UniqueConstraint("assignment_id", "student_id"),)
    assignment_id: Mapped[str] = mapped_column(ForeignKey("assignments.id", ondelete="CASCADE"))
    student_id: Mapped[str] = mapped_column(UUID(as_uuid=False))
    submission_id: Mapped[str] = mapped_column(ForeignKey("submissions.id"))


class Outcome(Entity):
    __tablename__ = "outcomes"
    __table_args__ = (UniqueConstraint("assignment_id", "student_id"),)
    assignment_id: Mapped[str] = mapped_column(ForeignKey("assignments.id", ondelete="CASCADE"))
    student_id: Mapped[str] = mapped_column(UUID(as_uuid=False))
    status: Mapped[str]
    submission_id: Mapped[str | None] = mapped_column(ForeignKey("submissions.id"))


class Outbox(Entity):
    __tablename__ = "outbox"
    topic: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSONB)
    sent: Mapped[bool] = mapped_column(Boolean, index=True)


class Inbox(Base):
    __tablename__ = "inbox"
    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True)
    payload: Mapped[dict] = mapped_column(JSONB)


class RequestReceipt(Base):
    __tablename__ = "requests"
    id: Mapped[str] = mapped_column(primary_key=True)
    operation: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSONB)
    response: Mapped[dict | None] = mapped_column(JSONB)

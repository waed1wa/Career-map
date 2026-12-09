"""Хранение проектов и заявок в PostgreSQL (таблицы projects и applications из ER-диаграммы)."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    ARRAY,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    select,
)
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.db import Base
from app.modules.projects.domain import Application, ApplicationStatus, Project


class ProjectRow(Base):
    __tablename__ = "projects"

    id: Mapped[UUID] = mapped_column(primary_key=True)
    organizer_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    title: Mapped[str] = mapped_column(String(120))
    description: Mapped[str] = mapped_column(Text)
    skills: Mapped[list[str]] = mapped_column(ARRAY(String(50)))
    is_open: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class ApplicationRow(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("student_id", "project_id", name="applications_one_per_project"),
        CheckConstraint(
            "status IN ('submitted', 'accepted', 'rejected', 'expired')", name="applications_status_check"
        ),
        # Инвариант «отказ только с причиной» держим и в базе, а не только в коде
        CheckConstraint(
            "status <> 'rejected' OR reject_reason IS NOT NULL", name="applications_reject_reason_check"
        ),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    student_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    project_id: Mapped[UUID] = mapped_column(ForeignKey("projects.id"))
    status: Mapped[str] = mapped_column(String(20))
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reject_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    reminder_sent: Mapped[bool] = mapped_column(Boolean, default=False)


def _to_project(row: ProjectRow) -> Project:
    return Project(
        id=row.id,
        organizer_id=row.organizer_id,
        title=row.title,
        description=row.description,
        skills=tuple(row.skills),
        created_at=row.created_at,
        is_open=row.is_open,
    )


class SqlProjectRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, project: Project) -> None:
        self._session.add(
            ProjectRow(
                id=project.id,
                organizer_id=project.organizer_id,
                title=project.title,
                description=project.description,
                skills=list(project.skills),
                is_open=project.is_open,
                created_at=project.created_at,
            )
        )
        self._session.commit()

    def get(self, project_id: UUID) -> Project | None:
        row = self._session.get(ProjectRow, project_id)
        return _to_project(row) if row else None

    def list_open(self) -> list[Project]:
        rows = self._session.scalars(
            select(ProjectRow).where(ProjectRow.is_open.is_(True)).order_by(ProjectRow.created_at.desc())
        )
        return [_to_project(r) for r in rows]


class SqlApplicationRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, application: Application) -> None:
        self._session.add(
            ApplicationRow(
                id=application.id,
                student_id=UUID(application.student_id),
                project_id=UUID(application.project_id),
                status=application.status.value,
                submitted_at=application.submitted_at,
                deadline_at=application.deadline,
                reject_reason=application.reject_reason,
                reminder_sent=application.reminder_sent,
            )
        )
        self._session.commit()

    def for_project(self, project_id: str) -> list[Application]:
        rows = self._session.scalars(
            select(ApplicationRow)
            .where(ApplicationRow.project_id == UUID(project_id))
            .order_by(ApplicationRow.submitted_at)
        )
        return [_to_application(r) for r in rows]

    def find(self, student_id: str, project_id: str) -> Application | None:
        row = self._session.scalar(
            select(ApplicationRow).where(
                ApplicationRow.student_id == UUID(student_id), ApplicationRow.project_id == UUID(project_id)
            )
        )
        return _to_application(row) if row else None


def _to_application(row: ApplicationRow) -> Application:
    return Application(
        id=row.id,
        student_id=str(row.student_id),
        project_id=str(row.project_id),
        submitted_at=row.submitted_at,
        status=ApplicationStatus(row.status),
        reject_reason=row.reject_reason,
        reminder_sent=row.reminder_sent,
    )

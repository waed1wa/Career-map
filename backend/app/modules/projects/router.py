"""Модуль «Проекты и заявки» (неделя 3): создать проект, список проектов, подать заявку.

Ответ организатора, напоминания и «просрочена» — неделя 5 (планировщик).
"""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.modules.auth.router import CurrentUser
from app.modules.catalog.repository import FileCatalog, get_catalog
from app.modules.projects.domain import Project, ProjectError
from app.modules.projects.service import (
    AlreadyAppliedError,
    ProjectAccessError,
    ProjectNotFoundError,
    ProjectService,
)
from app.modules.projects.sql_repo import SqlApplicationRepository, SqlProjectRepository

router = APIRouter(prefix="/projects", tags=["projects"])

Catalog = Annotated[FileCatalog, Depends(get_catalog)]


def get_project_service(
    session: Annotated[Session, Depends(get_session)], catalog: Catalog
) -> ProjectService:
    known = {s.id for s in catalog.skills()}
    return ProjectService(SqlProjectRepository(session), SqlApplicationRepository(session), known)


Service = Annotated[ProjectService, Depends(get_project_service)]


class ProjectIn(BaseModel):
    title: str
    description: str
    skills: list[str]


def _http_error(error: ProjectError) -> HTTPException:
    if isinstance(error, ProjectAccessError):
        return HTTPException(status.HTTP_403_FORBIDDEN, str(error))
    if isinstance(error, ProjectNotFoundError):
        return HTTPException(status.HTTP_404_NOT_FOUND, str(error))
    if isinstance(error, AlreadyAppliedError):
        return HTTPException(status.HTTP_409_CONFLICT, str(error))
    return HTTPException(422, str(error))


def _out(project: Project, catalog: FileCatalog) -> dict[str, object]:
    skills = []
    for skill_id in project.skills:
        skill = catalog.skill(skill_id)
        skills.append({"id": skill_id, "title": skill.title if skill else skill_id})
    return {
        "id": str(project.id),
        "title": project.title,
        "description": project.description,
        "skills": skills,
        "is_open": project.is_open,
        "created_at": project.created_at.isoformat(),
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    data: ProjectIn, user: CurrentUser, service: Service, catalog: Catalog
) -> dict[str, object]:
    """Только организатор. Навыки — id из справочника, по ним потом считаем совпадение со студентом."""
    try:
        return _out(service.create(user, data.title, data.description, data.skills), catalog)
    except ProjectError as error:
        raise _http_error(error) from error


@router.get("")
def list_projects(service: Service, catalog: Catalog) -> list[dict[str, object]]:
    """Открытые проекты, новые сверху. Без входа: каталог видит и гость."""
    return [_out(p, catalog) for p in service.list_open()]


@router.get("/{project_id}")
def get_project(project_id: UUID, service: Service, catalog: Catalog) -> dict[str, object]:
    try:
        return _out(service.get(project_id), catalog)
    except ProjectError as error:
        raise _http_error(error) from error


@router.get("/{project_id}/applications")
def project_applications(project_id: UUID, user: CurrentUser, service: Service) -> list[dict[str, object]]:
    """Только организатор этого проекта (TC-09). Остальным — 403, даже другим организаторам."""
    try:
        applications = service.applications_of(user, project_id)
    except ProjectError as error:
        raise _http_error(error) from error
    return [
        {
            "id": str(a.id),
            "status": a.status.value,
            "submitted_at": a.submitted_at.isoformat(),
            "answer_until": a.deadline.isoformat(),
        }
        for a in applications
    ]


@router.post("/{project_id}/applications", status_code=status.HTTP_201_CREATED)
def apply(project_id: UUID, user: CurrentUser, service: Service) -> dict[str, object]:
    """Только студент. Срок ответа организатора — 7 дней, ставится сразу (ФП-6 из CJM)."""
    try:
        application = service.apply(user, project_id)
    except ProjectError as error:
        raise _http_error(error) from error
    return {
        "id": str(application.id),
        "project_id": application.project_id,
        "status": application.status.value,
        "submitted_at": application.submitted_at.isoformat(),
        "answer_until": application.deadline.isoformat(),
    }

"""Сценарии модуля: создать проект, посмотреть проекты, подать заявку (прецеденты из диаграммы)."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID

from app.modules.auth.domain import User
from app.modules.projects.domain import Application, Project, ProjectError
from app.modules.projects.ports import ApplicationRepository, ProjectRepository


class ProjectAccessError(ProjectError):
    """Действие не для этой роли — для API это 403."""


class ProjectNotFoundError(ProjectError):
    """Такого проекта нет — для API это 404."""


class AlreadyAppliedError(ProjectError):
    """Студент уже подавал заявку на этот проект — для API это 409."""


class ProjectService:
    def __init__(
        self,
        projects: ProjectRepository,
        applications: ApplicationRepository,
        known_skills: set[str],
        clock: Callable[[], datetime] = lambda: datetime.now(UTC),
    ):
        self._projects = projects
        self._applications = applications
        self._known_skills = known_skills
        self._clock = clock

    def create(self, user: User, title: str, description: str, skills: list[str]) -> Project:
        raise NotImplementedError

    def list_open(self) -> list[Project]:
        raise NotImplementedError

    def get(self, project_id: UUID) -> Project:
        raise NotImplementedError

    def apply(self, user: User, project_id: UUID) -> Application:
        raise NotImplementedError

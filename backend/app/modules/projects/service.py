"""Сценарии модуля: создать проект, посмотреть проекты, подать заявку (прецеденты из диаграммы)."""

from collections.abc import Callable
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.modules.auth.domain import Role, User
from app.modules.projects.domain import Application, Project, ProjectError, check_project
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
        if user.role != Role.ORGANIZER:
            raise ProjectAccessError("Создавать проекты могут только организаторы")
        title, description, clean_skills = check_project(title, description, skills, self._known_skills)
        project = Project(uuid4(), user.id, title, description, clean_skills, created_at=self._clock())
        self._projects.add(project)
        return project

    def list_open(self) -> list[Project]:
        return self._projects.list_open()

    def get(self, project_id: UUID) -> Project:
        project = self._projects.get(project_id)
        if project is None:
            raise ProjectNotFoundError("Такого проекта нет")
        return project

    def applications_of(self, user: User, project_id: UUID) -> list[Application]:
        """TC-09: заявки (и данные студентов в них) видит только организатор этого проекта."""
        project = self.get(project_id)
        if user.role != Role.ORGANIZER or project.organizer_id != user.id:
            raise ProjectAccessError("Заявки видит только организатор этого проекта")
        return self._applications.for_project(str(project.id))

    def apply(self, user: User, project_id: UUID) -> Application:
        """Срок ответа организатора (+7 дней) ставится сразу при подаче — инвариант из архитектуры."""
        if user.role != Role.STUDENT:
            raise ProjectAccessError("Подавать заявки могут только студенты")
        project = self.get(project_id)
        if not project.is_open:
            raise ProjectError("Набор в проект закрыт")
        if self._applications.find(str(user.id), str(project.id)) is not None:
            raise AlreadyAppliedError("Вы уже подали заявку на этот проект")
        application = Application(
            student_id=str(user.id), project_id=str(project.id), submitted_at=self._clock()
        )
        self._applications.add(application)
        return application

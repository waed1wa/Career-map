"""Порты модуля «Проекты и заявки» и их версии в памяти для тестов."""

from typing import Protocol
from uuid import UUID

from app.modules.projects.domain import Application, Project


class ProjectRepository(Protocol):
    def add(self, project: Project) -> None: ...

    def get(self, project_id: UUID) -> Project | None: ...

    def list_open(self) -> list[Project]: ...


class ApplicationRepository(Protocol):
    def add(self, application: Application) -> None: ...

    def find(self, student_id: str, project_id: str) -> Application | None: ...

    def for_project(self, project_id: str) -> list[Application]: ...


class InMemoryProjects:
    def __init__(self) -> None:
        self.items: dict[UUID, Project] = {}

    def add(self, project: Project) -> None:
        self.items[project.id] = project

    def get(self, project_id: UUID) -> Project | None:
        return self.items.get(project_id)

    def list_open(self) -> list[Project]:
        return sorted((p for p in self.items.values() if p.is_open), key=lambda p: p.created_at, reverse=True)


class InMemoryApplications:
    def __init__(self) -> None:
        self.items: list[Application] = []

    def add(self, application: Application) -> None:
        self.items.append(application)

    def find(self, student_id: str, project_id: str) -> Application | None:
        return next(
            (a for a in self.items if a.student_id == student_id and a.project_id == project_id), None
        )

    def for_project(self, project_id: str) -> list[Application]:
        return sorted((a for a in self.items if a.project_id == project_id), key=lambda a: a.submitted_at)

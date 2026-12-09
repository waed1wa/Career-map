"""Проекты и заявки: правила полей (граничные значения, лекция 9) и роли."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.modules.auth.domain import Role, User
from app.modules.projects.domain import (
    DESCRIPTION_MIN,
    SKILLS_MAX,
    TITLE_MAX,
    ApplicationStatus,
    Project,
    ProjectError,
    check_project,
)
from app.modules.projects.ports import InMemoryApplications, InMemoryProjects
from app.modules.projects.service import (
    AlreadyAppliedError,
    ProjectAccessError,
    ProjectNotFoundError,
    ProjectService,
)

KNOWN = {"python", "sql", "git", "react", "docker", "excel", "figma", "linux", "pandas", "testing", "oop"}
NOW = datetime(2026, 12, 1, 12, 0, tzinfo=UTC)
DESCRIPTION = "Бот для расписания кафедры, нужен бэкенд на Python"


def user(role: Role) -> User:
    return User(id=uuid4(), email=f"{role}@mail.ru", password_hash="x", role=role, consent_at=NOW)


ORGANIZER = user(Role.ORGANIZER)
STUDENT = user(Role.STUDENT)


def make_service() -> ProjectService:
    return ProjectService(InMemoryProjects(), InMemoryApplications(), KNOWN, clock=lambda: NOW)


# ---------- поля проекта ----------


@pytest.mark.parametrize(
    "title", ["Бот", "  Бот  ", "Б" * TITLE_MAX], ids=["3_chars", "spaces_trimmed", "max"]
)
def test_title_allowed(title):
    assert check_project(title, DESCRIPTION, ["python"], KNOWN)[0] == title.strip()


@pytest.mark.parametrize(
    "title", ["Бо", "   ", "Б" * (TITLE_MAX + 1)], ids=["2_chars", "only_spaces", "max_plus_1"]
)
def test_title_rejected(title):
    with pytest.raises(ProjectError, match="Название"):
        check_project(title, DESCRIPTION, ["python"], KNOWN)


def test_description_boundaries():
    check_project("Бот", "о" * DESCRIPTION_MIN, ["python"], KNOWN)
    with pytest.raises(ProjectError, match="Описание"):
        check_project("Бот", "о" * (DESCRIPTION_MIN - 1), ["python"], KNOWN)


def test_skills_boundaries():
    ten = sorted(KNOWN)[:SKILLS_MAX]
    assert len(check_project("Бот", DESCRIPTION, ten, KNOWN)[2]) == SKILLS_MAX

    with pytest.raises(ProjectError, match="от 1 до 10"):
        check_project("Бот", DESCRIPTION, [], KNOWN)
    with pytest.raises(ProjectError, match="от 1 до 10"):
        check_project("Бот", DESCRIPTION, sorted(KNOWN), KNOWN)  # 11 навыков


def test_unknown_skill_rejected():
    with pytest.raises(ProjectError, match="kotlin"):
        check_project("Бот", DESCRIPTION, ["python", "kotlin"], KNOWN)


def test_duplicate_skills_merged():
    assert check_project("Бот", DESCRIPTION, ["python", "python", "sql"], KNOWN)[2] == ("python", "sql")


# ---------- создание и список ----------


def test_organizer_creates_project():
    service = make_service()

    project = service.create(ORGANIZER, "Бот кафедры", DESCRIPTION, ["python", "sql"])

    assert project.organizer_id == ORGANIZER.id
    assert service.list_open() == [project]
    assert service.get(project.id) == project


def test_student_cannot_create_project():
    with pytest.raises(ProjectAccessError):
        make_service().create(STUDENT, "Бот кафедры", DESCRIPTION, ["python"])


def test_list_shows_only_open_newest_first():
    projects = InMemoryProjects()
    old = Project(uuid4(), ORGANIZER.id, "Старый", DESCRIPTION, ("git",), NOW - timedelta(days=2))
    new = Project(uuid4(), ORGANIZER.id, "Новый", DESCRIPTION, ("git",), NOW)
    closed = Project(uuid4(), ORGANIZER.id, "Закрыт", DESCRIPTION, ("git",), NOW, is_open=False)
    for p in (old, new, closed):
        projects.add(p)

    service = ProjectService(projects, InMemoryApplications(), KNOWN, clock=lambda: NOW)

    assert service.list_open() == [new, old]


def test_unknown_project():
    with pytest.raises(ProjectNotFoundError):
        make_service().get(uuid4())


# ---------- заявка ----------


def test_student_applies_and_gets_deadline_in_7_days():
    service = make_service()
    project = service.create(ORGANIZER, "Бот кафедры", DESCRIPTION, ["python"])

    application = service.apply(STUDENT, project.id)

    assert application.status == ApplicationStatus.SUBMITTED
    assert application.deadline == NOW + timedelta(days=7)
    assert application.student_id == str(STUDENT.id)


def test_organizer_cannot_apply():
    service = make_service()
    project = service.create(ORGANIZER, "Бот кафедры", DESCRIPTION, ["python"])

    with pytest.raises(ProjectAccessError):
        service.apply(ORGANIZER, project.id)


def test_second_application_to_same_project():
    service = make_service()
    project = service.create(ORGANIZER, "Бот кафедры", DESCRIPTION, ["python"])
    service.apply(STUDENT, project.id)

    with pytest.raises(AlreadyAppliedError):
        service.apply(STUDENT, project.id)


def test_cannot_apply_to_closed_project():
    projects = InMemoryProjects()
    closed = Project(uuid4(), ORGANIZER.id, "Закрыт", DESCRIPTION, ("git",), NOW, is_open=False)
    projects.add(closed)
    service = ProjectService(projects, InMemoryApplications(), KNOWN, clock=lambda: NOW)

    with pytest.raises(ProjectError, match="закрыт"):
        service.apply(STUDENT, closed.id)


def test_cannot_apply_to_unknown_project():
    with pytest.raises(ProjectNotFoundError):
        make_service().apply(STUDENT, uuid4())


# ---------- TC-09: заявки проекта видит только его организатор ----------


def test_organizer_sees_applications_of_own_project():
    service = make_service()
    project = service.create(ORGANIZER, "Бот кафедры", DESCRIPTION, ["python"])
    service.apply(STUDENT, project.id)

    assert [a.student_id for a in service.applications_of(ORGANIZER, project.id)] == [str(STUDENT.id)]


@pytest.mark.parametrize("who", ["other_organizer", "student"])
def test_others_cannot_see_applications(who):
    service = make_service()
    project = service.create(ORGANIZER, "Бот кафедры", DESCRIPTION, ["python"])
    viewer = user(Role.ORGANIZER) if who == "other_organizer" else STUDENT

    with pytest.raises(ProjectAccessError, match="только организатор этого проекта"):
        service.applications_of(viewer, project.id)

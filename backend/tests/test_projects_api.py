"""API проектов и заявок. Тесты идут в CI, где есть FastAPI. База подменена памятью."""

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from app.modules.auth.ports import InMemoryUserRepository  # noqa: E402
from app.modules.auth.router import get_auth_service  # noqa: E402
from app.modules.auth.security import PasswordHasher, TokenService  # noqa: E402
from app.modules.auth.service import AuthService  # noqa: E402
from app.modules.catalog.repository import load_catalog  # noqa: E402
from app.modules.projects.ports import InMemoryApplications, InMemoryProjects  # noqa: E402
from app.modules.projects.router import get_project_service  # noqa: E402
from app.modules.projects.service import ProjectService  # noqa: E402

PROJECT = {
    "title": "Бот расписания кафедры",
    "description": "Телеграм-бот с расписанием, нужен бэкенд на Python и база",
    "skills": ["python", "sql"],
}


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    auth = AuthService(
        InMemoryUserRepository(),
        PasswordHasher(iterations=1_000),
        TokenService("test-secret-test-secret-test-secret", 3600),
    )
    known = {s.id for s in load_catalog().skills()}
    projects = ProjectService(InMemoryProjects(), InMemoryApplications(), known)
    app.dependency_overrides[get_auth_service] = lambda: auth
    app.dependency_overrides[get_project_service] = lambda: projects
    return TestClient(app)


def login(client: TestClient, email: str, role: str) -> dict[str, str]:
    client.post(
        "/api/auth/register", json={"email": email, "password": "secret123", "role": role, "consent": True}
    )
    token = client.post("/api/auth/login", json={"email": email, "password": "secret123"}).json()[
        "access_token"
    ]
    return {"Authorization": f"Bearer {token}"}


def test_organizer_creates_and_everyone_sees(client):
    organizer = login(client, "kafedra@mail.ru", "organizer")

    created = client.post("/api/projects", json=PROJECT, headers=organizer)

    assert created.status_code == 201
    assert created.json()["skills"] == [
        {"id": "python", "title": "Основы Python"},
        {"id": "sql", "title": "SQL и базы данных"},
    ]
    listed = client.get("/api/projects").json()  # без входа
    assert [p["title"] for p in listed] == ["Бот расписания кафедры"]


def test_student_cannot_create_project(client):
    student = login(client, "student@mail.ru", "student")

    response = client.post("/api/projects", json=PROJECT, headers=student)

    assert response.status_code == 403


def test_create_without_login_is_401(client):
    assert client.post("/api/projects", json=PROJECT).status_code == 401


def test_bad_project_is_422(client):
    organizer = login(client, "kafedra@mail.ru", "organizer")

    response = client.post("/api/projects", json={**PROJECT, "skills": ["kotlin"]}, headers=organizer)

    assert response.status_code == 422
    assert "kotlin" in response.json()["detail"]


def test_student_applies_once_with_7_day_deadline(client):
    organizer = login(client, "kafedra@mail.ru", "organizer")
    student = login(client, "student@mail.ru", "student")
    project_id = client.post("/api/projects", json=PROJECT, headers=organizer).json()["id"]

    first = client.post(f"/api/projects/{project_id}/applications", headers=student)
    second = client.post(f"/api/projects/{project_id}/applications", headers=student)

    assert first.status_code == 201
    assert first.json()["status"] == "submitted"
    assert first.json()["answer_until"] > first.json()["submitted_at"]
    assert second.status_code == 409


def test_unknown_project_is_404(client):
    response = client.get("/api/projects/00000000-0000-0000-0000-000000000000")

    assert response.status_code == 404


def test_only_own_organizer_sees_applications(client):
    """TC-09: чужой организатор и студент получают 403."""
    owner = login(client, "kafedra@mail.ru", "organizer")
    stranger = login(client, "drugoy@mail.ru", "organizer")
    student = login(client, "student@mail.ru", "student")
    project_id = client.post("/api/projects", json=PROJECT, headers=owner).json()["id"]
    client.post(f"/api/projects/{project_id}/applications", headers=student)

    assert len(client.get(f"/api/projects/{project_id}/applications", headers=owner).json()) == 1
    assert client.get(f"/api/projects/{project_id}/applications", headers=stranger).status_code == 403
    assert client.get(f"/api/projects/{project_id}/applications", headers=student).status_code == 403

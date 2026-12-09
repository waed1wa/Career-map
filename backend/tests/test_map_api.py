"""API карты через очередь. Тесты идут в CI, где есть FastAPI. Очередь и база подменены памятью."""

import pytest

pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import create_app  # noqa: E402
from app.modules.auth.ports import InMemoryUserRepository  # noqa: E402
from app.modules.auth.router import get_auth_service  # noqa: E402
from app.modules.auth.security import PasswordHasher, TokenService  # noqa: E402
from app.modules.auth.service import AuthService  # noqa: E402
from app.modules.career_map.builder import MapBuilder  # noqa: E402
from app.modules.career_map.domain import SkillId  # noqa: E402
from app.modules.career_map.jobs import MapJob, save_version  # noqa: E402
from app.modules.career_map.ports import InMemoryMaps  # noqa: E402
from app.modules.career_map.router import get_map_queue, get_map_repository  # noqa: E402
from app.modules.career_map.serialize import map_to_dict  # noqa: E402
from app.modules.catalog.repository import load_catalog  # noqa: E402


class ImmediateMapQueue:
    """Строит карту сразу — как задача в Celery, только без ожидания."""

    def __init__(self, maps: InMemoryMaps):
        self.maps = maps
        self.jobs: dict[str, MapJob] = {}

    def submit(self, profession_id, skills, user_id):
        catalog = load_catalog()
        career_map = MapBuilder(catalog).build(profession_id, {SkillId(s) for s in skills})
        content = map_to_dict(career_map, catalog.profession(profession_id).title)
        if user_id:
            content = {
                **content,
                "version": save_version(self.maps, user_id, profession_id, skills, content).version,
            }
        job_id = f"job-{len(self.jobs) + 1}"
        self.jobs[job_id] = MapJob("done", content=content)
        return job_id

    def status(self, job_id):
        return self.jobs.get(job_id, MapJob("pending"))


@pytest.fixture
def client() -> TestClient:
    app = create_app()
    maps = InMemoryMaps()
    auth = AuthService(
        InMemoryUserRepository(),
        PasswordHasher(iterations=1_000),
        TokenService("test-secret-test-secret-test-secret", 3600),
    )
    queue = ImmediateMapQueue(maps)
    app.dependency_overrides[get_auth_service] = lambda: auth
    app.dependency_overrides[get_map_queue] = lambda: queue
    app.dependency_overrides[get_map_repository] = lambda: maps
    return TestClient(app)


def student(client: TestClient) -> dict[str, str]:
    body = {"email": "s@mail.ru", "password": "secret123", "role": "student", "consent": True}
    client.post("/api/auth/register", json=body)
    token = client.post("/api/auth/login", json={"email": "s@mail.ru", "password": "secret123"}).json()
    return {"Authorization": f"Bearer {token['access_token']}"}


def test_guest_gets_map_through_queue(client):
    job = client.post("/api/career-map", json={"profession_id": "backend-junior", "skills": ["git"]})

    assert job.status_code == 202
    status = client.get(f"/api/career-map/jobs/{job.json()['job_id']}").json()
    assert status["status"] == "done"
    assert 6 <= len(status["map"]["steps"]) <= 8
    assert "version" not in status["map"]  # карту гостя не храним


def test_student_map_is_saved_with_versions(client):
    headers = student(client)
    skills = ["git", "linux", "python", "oop", "sql"]
    # После освоения HTTP API остаётся пять новых шагов, поэтому освоенный навык тоже отображается.
    for version, known_skills, expected_status in (
        (1, skills, "current"),
        (2, [*skills, "http-api"], "done"),
    ):
        job = client.post(
            "/api/career-map",
            json={"profession_id": "backend-junior", "skills": known_skills},
            headers=headers,
        )
        assert job.status_code == 202

        response = client.get("/api/career-map/me", headers=headers)
        assert response.status_code == 200
        mine = response.json()

        assert mine["version"] == version
        statuses = {step["skill"]: step["status"] for step in mine["steps"]}
        assert statuses["http-api"] == expected_status


def test_bad_request_is_422(client):
    response = client.post("/api/career-map", json={"profession_id": "backend-junior", "skills": ["kotlin"]})

    assert response.status_code == 422
    assert "kotlin" in response.json()["detail"]


def test_my_map_needs_login(client):
    assert client.get("/api/career-map/me").status_code == 401


def test_bad_token_is_401_even_for_guest_route(client):
    headers = {"Authorization": "Bearer fake-token"}

    assert (
        client.post(
            "/api/career-map", json={"profession_id": "backend-junior", "skills": []}, headers=headers
        ).status_code
        == 401
    )

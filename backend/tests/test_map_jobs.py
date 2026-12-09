"""Карта через очередь: проверка запроса, версии карт, статус задачи для клиента."""

from datetime import UTC, datetime, timedelta

import pytest

from app.modules.career_map.jobs import (
    QUEUE_FAILED,
    MapRequestError,
    check_request,
    map_job_from_celery,
    save_version,
)
from app.modules.career_map.ports import InMemoryMaps
from app.modules.catalog.repository import load_catalog

catalog = load_catalog()


def test_good_request_drops_duplicates():
    assert check_request(catalog, "backend-junior", ["python", "git", "python"]) == ["python", "git"]


def test_empty_skills_is_fine():
    """Новичок без навыков — тоже верный запрос: карта начнётся с первого шага."""
    assert check_request(catalog, "data-analyst-junior", []) == []


@pytest.mark.parametrize(
    ("profession", "skills", "message"),
    [
        ("devops-senior", [], "Такой профессии нет"),
        ("backend-junior", ["python", "kotlin"], "kotlin"),
        ("backend-junior", [f"s{i}" for i in range(61)], "Слишком много"),
    ],
    ids=["unknown_profession", "unknown_skill", "too_many_skills"],
)
def test_bad_requests(profession, skills, message):
    with pytest.raises(MapRequestError, match=message):
        check_request(catalog, profession, skills)


T0 = datetime(2026, 12, 8, 12, 0, tzinfo=UTC)


def test_versions_grow_per_student():
    maps = InMemoryMaps()

    first = save_version(maps, "u1", "backend-junior", ["git"], {"steps": []}, clock=lambda: T0)
    second = save_version(maps, "u1", "backend-junior", ["git", "python"], {"steps": []}, clock=lambda: T0)
    other = save_version(maps, "u2", "frontend-junior", [], {"steps": []}, clock=lambda: T0)

    assert (first.version, second.version, other.version) == (1, 2, 1)
    assert maps.latest("u1") == second


def test_old_versions_are_kept():
    """Пересборка не затирает прошлую карту — видно, как студент продвигался."""
    maps = InMemoryMaps()
    save_version(maps, "u1", "backend-junior", [], {"steps": []}, clock=lambda: T0)
    save_version(maps, "u1", "backend-junior", ["git"], {"steps": []}, clock=lambda: T0 + timedelta(days=1))

    assert len(maps.items) == 2


def test_no_maps_yet():
    assert InMemoryMaps().latest("u1") is None


@pytest.mark.parametrize("state", ["PENDING", "STARTED", "RETRY"])
def test_job_still_building(state):
    assert map_job_from_celery(state, None).state == "pending"


def test_job_done():
    job = map_job_from_celery("SUCCESS", {"profession_id": "backend-junior", "steps": []})

    assert job.state == "done" and job.content == {"profession_id": "backend-junior", "steps": []}


@pytest.mark.parametrize(("state", "result"), [("FAILURE", None), ("REVOKED", None), ("SUCCESS", "мусор")])
def test_job_failed(state, result):
    job = map_job_from_celery(state, result)

    assert (job.state, job.error) == ("failed", QUEUE_FAILED)

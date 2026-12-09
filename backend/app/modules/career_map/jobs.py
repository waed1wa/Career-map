"""Карта через очередь (неделя 4): запрос → задача в Celery → статус для клиента → сохранение версии.

API не ждёт LLM: сразу отдаёт номер задачи, клиент спрашивает статус раз в 2 секунды (НФТ «карта за 30 с»).
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Protocol

from app.modules.career_map.ports import MapRepository, SavedMap
from app.modules.catalog.repository import FileCatalog, UnknownProfessionError

MAX_SKILLS = 60  # больше навыков, чем в справочнике, быть не может


class MapRequestError(ValueError):
    """Запрос на карту составлен неверно. Текст показываем студенту."""


@dataclass(frozen=True)
class MapJob:
    state: str  # pending | done | failed
    content: dict[str, object] | None = None
    error: str | None = None


class MapQueue(Protocol):
    def submit(self, profession_id: str, skills: list[str], user_id: str | None) -> str: ...

    def status(self, job_id: str) -> MapJob: ...


def check_request(catalog: FileCatalog, profession_id: str, skills: list[str]) -> list[str]:
    """Профессия и навыки только из справочника; повторы убираем."""
    try:
        catalog.profession(profession_id)
    except UnknownProfessionError:
        raise MapRequestError("Такой профессии нет в справочнике") from None
    unique = list(dict.fromkeys(skills))
    if len(unique) > MAX_SKILLS:
        raise MapRequestError("Слишком много навыков")
    unknown = [s for s in unique if catalog.skill(s) is None]
    if unknown:
        raise MapRequestError(f"Таких навыков нет в справочнике: {', '.join(unknown)}")
    return unique


def save_version(
    maps: MapRepository,
    user_id: str,
    profession_id: str,
    skills: list[str],
    content: dict[str, object],
    clock: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> SavedMap:
    """Каждая пересборка (например, «навык закрыт») — новая версия: видно, как студент продвигается."""
    previous = maps.latest(user_id)
    saved = SavedMap(
        user_id=user_id,
        version=(previous.version + 1) if previous else 1,
        profession_id=profession_id,
        skills=tuple(skills),
        content=content,
        created_at=clock(),
    )
    maps.add(saved)
    return saved


QUEUE_FAILED = "Не получилось построить карту. Попробуйте ещё раз"


def map_job_from_celery(state: str, result: object) -> MapJob:
    if state == "SUCCESS" and isinstance(result, dict) and "steps" in result:
        return MapJob("done", content=result)
    if state in ("SUCCESS", "FAILURE", "REVOKED"):
        return MapJob("failed", error=QUEUE_FAILED)
    return MapJob("pending")

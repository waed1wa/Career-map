"""Порты (интерфейсы) модуля карты. Реализации-адаптеры подключаются при запуске."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol

from app.modules.career_map.domain import CareerMap, RequiredSkill, SkillId


class CatalogRepository(Protocol):
    """Справочник: что нужно для профессии и в каком порядке это учить."""

    def required_skills(self, profession_id: str) -> list[RequiredSkill]: ...

    def prerequisites(self) -> dict[SkillId, set[SkillId]]: ...


class Explainer(Protocol):
    """Пишет пояснения «почему этот шаг». Шаги не выбирает — только текст."""

    def explain(self, career_map: CareerMap) -> dict[SkillId, str]: ...


class MapRepository(Protocol):
    """Сохранённые карты студента. Каждая пересборка — новая версия, старые не затираем."""

    def add(self, saved: "SavedMap") -> None: ...

    def latest(self, user_id: str) -> "SavedMap | None": ...


@dataclass(frozen=True)
class SavedMap:
    user_id: str
    version: int
    profession_id: str
    skills: tuple[str, ...]
    content: dict[str, object]  # карта в том виде, в каком её получает клиент
    created_at: datetime


class InMemoryMaps:
    def __init__(self) -> None:
        self.items: list[SavedMap] = []

    def add(self, saved: SavedMap) -> None:
        self.items.append(saved)

    def latest(self, user_id: str) -> SavedMap | None:
        mine = [m for m in self.items if m.user_id == user_id]
        return max(mine, key=lambda m: m.version) if mine else None

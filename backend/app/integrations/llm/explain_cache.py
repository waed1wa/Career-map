"""Кэш пояснений LLM по навыку (неделя 4, риск Р-5 — лимиты и стоимость GigaChat).

Текст «зачем учить SQL» один для всех студентов, поэтому спрашиваем LLM один раз на навык,
а дальше берём из Redis. 100 студентов с похожими картами — это десятки запросов, а не сотни.
Если Redis недоступен, просто спрашиваем LLM: кэш ускоряет, но не должен ломать карту.
"""

import logging
from typing import Protocol

from app.integrations.llm.gateway import LlmUnavailable
from app.modules.career_map.domain import CareerMap, MapStep, SkillId

log = logging.getLogger(__name__)

TTL_SECONDS = 30 * 24 * 3600  # месяц: справочник за это время почти не меняется
CACHE_VERSION = "v1"  # поменяли запрос — поднимаем версию, и старые тексты больше не берутся


class Cache(Protocol):
    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str, ttl_seconds: int) -> None: ...


class Asker(Protocol):
    def ask(self, prompt: str) -> str: ...


def explain_prompt(step: MapStep) -> str:
    return f"Объясни студенту в 1–2 предложениях, зачем учить «{step.title}». Причина: {step.why}"


def cache_key(skill: SkillId) -> str:
    return f"explain:{CACHE_VERSION}:{skill.value}"


class CachedExplainer:
    """Порт Explainer для построителя карты: сначала кэш, потом LLM."""

    def __init__(self, llm: Asker, cache: Cache):
        self._llm = llm
        self._cache = cache

    def explain(self, career_map: CareerMap) -> dict[SkillId, str]:
        result: dict[SkillId, str] = {}
        for step in career_map.steps:
            text = self._from_cache(step.skill)
            if text is None:
                try:
                    text = self._llm.ask(explain_prompt(step))
                except LlmUnavailable:
                    continue  # у этого шага пояснения не будет, остальные — из кэша
                self._to_cache(step.skill, text)
            result[step.skill] = text
        return result

    def _from_cache(self, skill: SkillId) -> str | None:
        try:
            return self._cache.get(cache_key(skill))
        except Exception as error:
            log.warning("Кэш пояснений недоступен: %s", error)
            return None

    def _to_cache(self, skill: SkillId, text: str) -> None:
        try:
            self._cache.set(cache_key(skill), text, TTL_SECONDS)
        except Exception as error:
            log.warning("Не сохранили пояснение в кэш: %s", error)


class RedisCache:
    def __init__(self, url: str):
        import redis  # здесь, чтобы тесты кэша не требовали Redis

        self._redis = redis.Redis.from_url(url, socket_timeout=1, decode_responses=True)

    def get(self, key: str) -> str | None:
        value = self._redis.get(key)
        return str(value) if value is not None else None

    def set(self, key: str, value: str, ttl_seconds: int) -> None:
        self._redis.set(key, value, ex=ttl_seconds)

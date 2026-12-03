"""Кэш пояснений: LLM спрашиваем один раз на навык, а сбой кэша или LLM не ломает карту."""

from app.integrations.llm.explain_cache import CachedExplainer, cache_key
from app.integrations.llm.gateway import LlmUnavailable
from app.modules.career_map.builder import MapBuilder
from app.modules.career_map.domain import SkillId
from app.modules.catalog.repository import load_catalog


class DictCache:
    def __init__(self, broken: bool = False):
        self.data: dict[str, str] = {}
        self.broken = broken

    def get(self, key):
        if self.broken:
            raise ConnectionError("Redis лежит")
        return self.data.get(key)

    def set(self, key, value, ttl_seconds):
        if self.broken:
            raise ConnectionError("Redis лежит")
        self.data[key] = value


class CountingLlm:
    def __init__(self, fail_on: str | None = None):
        self.prompts: list[str] = []
        self.fail_on = fail_on

    def ask(self, prompt):
        self.prompts.append(prompt)
        if self.fail_on and self.fail_on in prompt:
            raise LlmUnavailable("таймаут")
        return f"Пояснение №{len(self.prompts)}"


def build(llm, cache):
    return MapBuilder(load_catalog(), CachedExplainer(llm, cache)).build("backend-junior", set())


def test_second_map_takes_explanations_from_cache():
    """Р-5: второй студент с той же картой не тратит ни одного запроса к LLM."""
    llm, cache = CountingLlm(), DictCache()

    first = build(llm, cache)
    asked = len(llm.prompts)
    second = build(llm, cache)

    assert asked == len(first.steps)
    assert len(llm.prompts) == asked  # новых запросов нет
    assert [s.explanation for s in second.steps] == [s.explanation for s in first.steps]


def test_broken_cache_does_not_break_map():
    llm = CountingLlm()

    career_map = build(llm, DictCache(broken=True))

    assert all(s.explanation for s in career_map.steps)


def test_one_failed_step_keeps_others():
    llm = CountingLlm(fail_on="SQL")

    career_map = build(llm, DictCache())

    by_skill = {s.skill.value: s.explanation for s in career_map.steps}
    assert by_skill["sql"] is None
    assert by_skill["git"] is not None


def test_failed_step_is_not_cached():
    cache = DictCache()
    build(CountingLlm(fail_on="SQL"), cache)

    assert cache_key(SkillId("sql")) not in cache.data
    assert cache_key(SkillId("git")) in cache.data

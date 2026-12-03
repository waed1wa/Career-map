"""Роутер модуля «Карьерная карта». Демо-карта для гостя на лендинге — уже по настоящему справочнику."""

from fastapi import APIRouter

from app.modules.career_map.builder import MapBuilder
from app.modules.career_map.domain import SkillId
from app.modules.career_map.serialize import map_to_dict
from app.modules.catalog.repository import get_catalog

router = APIRouter(prefix="/career-map", tags=["career-map"])


@router.get("/demo")
def demo_map() -> dict[str, object]:
    """Демо-карта для гостя: без регистрации и без резюме (вывод из исследования, ФП-3)."""
    catalog = get_catalog()
    career_map = MapBuilder(catalog).build("backend-junior", {SkillId("python"), SkillId("git")})
    return map_to_dict(career_map, catalog.profession("backend-junior").title)

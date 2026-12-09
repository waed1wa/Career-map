"""Роутер модуля «Карьерная карта». Демо-карта для гостя на лендинге — уже по настоящему справочнику."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.modules.auth.router import CurrentUser, OptionalUser
from app.modules.career_map.builder import MapBuilder
from app.modules.career_map.domain import SkillId
from app.modules.career_map.jobs import MapQueue, MapRequestError, check_request
from app.modules.career_map.ports import MapRepository
from app.modules.career_map.serialize import map_to_dict
from app.modules.catalog.repository import FileCatalog, get_catalog

router = APIRouter(prefix="/career-map", tags=["career-map"])

Catalog = Annotated[FileCatalog, Depends(get_catalog)]


def get_map_queue() -> MapQueue:
    from app.modules.career_map.celery_queue import CeleryMapQueue  # Celery нужен только здесь

    return CeleryMapQueue()


def get_map_repository(session: Annotated[Session, Depends(get_session)]) -> MapRepository:
    from app.modules.career_map.sql_repo import SqlMapRepository

    return SqlMapRepository(session)


Queue = Annotated[MapQueue, Depends(get_map_queue)]
Maps = Annotated[MapRepository, Depends(get_map_repository)]


class MapIn(BaseModel):
    profession_id: str = Field(max_length=50)
    skills: list[str] = Field(max_length=100)


@router.post("", status_code=status.HTTP_202_ACCEPTED)
def request_map(data: MapIn, catalog: Catalog, queue: Queue, user: OptionalUser) -> dict[str, str]:
    """Ставит построение карты в очередь и сразу отвечает номером задачи. Вошедшему карта сохранится."""
    try:
        skills = check_request(catalog, data.profession_id, data.skills)
    except MapRequestError as error:
        raise HTTPException(422, str(error)) from None
    return {"job_id": queue.submit(data.profession_id, skills, str(user.id) if user else None)}


@router.get("/jobs/{job_id}")
def map_job(job_id: str, queue: Queue) -> dict[str, object]:
    """pending — строим; done — карта готова; failed — текст для студента."""
    job = queue.status(job_id)
    answer: dict[str, object] = {"status": job.state}
    if job.content is not None:
        answer["map"] = job.content
    if job.error:
        answer["error"] = job.error
    return answer


@router.get("/me")
def my_map(user: CurrentUser, maps: Maps) -> dict[str, object]:
    """Последняя сохранённая карта студента — чтобы вернуться к ней в другой день."""
    saved = maps.latest(str(user.id))
    if saved is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Карты ещё нет — постройте её")
    return {**saved.content, "version": saved.version, "created_at": saved.created_at.isoformat()}


@router.get("/demo")
def demo_map() -> dict[str, object]:
    """Демо-карта для гостя: без регистрации и без резюме (вывод из исследования, ФП-3)."""
    catalog = get_catalog()
    career_map = MapBuilder(catalog).build("backend-junior", {SkillId("python"), SkillId("git")})
    return map_to_dict(career_map, catalog.profession("backend-junior").title)

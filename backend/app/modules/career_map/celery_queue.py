"""Очередь построения карты на Celery — адаптер порта MapQueue."""

from celery.result import AsyncResult

from app.modules.career_map.jobs import MapJob, map_job_from_celery
from app.worker import build_map, celery_app


class CeleryMapQueue:
    def submit(self, profession_id: str, skills: list[str], user_id: str | None) -> str:
        return str(build_map.delay(profession_id, skills, user_id).id)

    def status(self, job_id: str) -> MapJob:
        result = AsyncResult(job_id, app=celery_app)
        return map_job_from_celery(result.state, result.result if result.ready() else None)

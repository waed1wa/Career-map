"""Проект и заявка на проект. Здесь живут инварианты из архитектуры:

1. Отказ только с причиной.
2. За 7 дней организатор отвечает, иначе заявка «просрочена». На 5-й день — напоминание.
3. У проекта есть название, описание и навыки только из справочника — по ним считаем совпадение.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from uuid import UUID, uuid4

TITLE_MIN, TITLE_MAX = 3, 120
DESCRIPTION_MIN, DESCRIPTION_MAX = 20, 2000
SKILLS_MIN, SKILLS_MAX = 1, 10

REMINDER_AFTER = timedelta(days=5)
DEADLINE_AFTER = timedelta(days=7)


class ApplicationStatus(StrEnum):
    SUBMITTED = "submitted"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    EXPIRED = "expired"


class ApplicationError(Exception):
    """Нарушено правило заявки."""


class ProjectError(ValueError):
    """Проект заполнен не по правилам. Текст показываем организатору."""


@dataclass(frozen=True)
class Project:
    id: UUID
    organizer_id: UUID
    title: str
    description: str
    skills: tuple[str, ...]  # id навыков из справочника
    created_at: datetime
    is_open: bool = True


def check_project(
    title: str, description: str, skills: list[str], known_skills: set[str]
) -> tuple[str, str, tuple[str, ...]]:
    """Проверяет поля проекта и возвращает их очищенными."""
    title, description = title.strip(), description.strip()
    if not TITLE_MIN <= len(title) <= TITLE_MAX:
        raise ProjectError(f"Название — от {TITLE_MIN} до {TITLE_MAX} символов")
    if not DESCRIPTION_MIN <= len(description) <= DESCRIPTION_MAX:
        raise ProjectError(
            f"Описание — от {DESCRIPTION_MIN} до {DESCRIPTION_MAX} символов: что делаем и кого ищем"
        )
    unique = tuple(dict.fromkeys(skills))  # повторы убираем, порядок сохраняем
    if not SKILLS_MIN <= len(unique) <= SKILLS_MAX:
        raise ProjectError(f"Укажите от {SKILLS_MIN} до {SKILLS_MAX} навыков, которые нужны в проекте")
    unknown = [s for s in unique if s not in known_skills]
    if unknown:
        raise ProjectError(f"Таких навыков нет в справочнике: {', '.join(unknown)}")
    return title, description, unique


@dataclass
class Application:
    student_id: str
    project_id: str
    submitted_at: datetime
    status: ApplicationStatus = ApplicationStatus.SUBMITTED
    reject_reason: str | None = None
    reminder_sent: bool = field(default=False)
    id: UUID = field(default_factory=uuid4)

    @property
    def deadline(self) -> datetime:
        return self.submitted_at + DEADLINE_AFTER

    def accept(self) -> None:
        self._ensure_open()
        self.status = ApplicationStatus.ACCEPTED

    def reject(self, reason: str) -> None:
        self._ensure_open()
        if not reason or len(reason.strip()) < 10:
            raise ApplicationError("Отказ без причины запрещён: напишите хотя бы одно предложение")
        self.status = ApplicationStatus.REJECTED
        self.reject_reason = reason.strip()

    def needs_reminder(self, now: datetime) -> bool:
        """Напомнить организатору: прошло 5 дней, ответа нет, напоминания ещё не было."""
        return (
            self.status == ApplicationStatus.SUBMITTED
            and not self.reminder_sent
            and now - self.submitted_at >= REMINDER_AFTER
        )

    def expire_if_overdue(self, now: datetime) -> bool:
        """Вызывает планировщик раз в час. Возвращает True, если заявка только что стала просроченной."""
        if self.status == ApplicationStatus.SUBMITTED and now >= self.deadline:
            self.status = ApplicationStatus.EXPIRED
            return True
        return False

    def _ensure_open(self) -> None:
        if self.status != ApplicationStatus.SUBMITTED:
            raise ApplicationError(f"Заявка уже закрыта: {self.status}")

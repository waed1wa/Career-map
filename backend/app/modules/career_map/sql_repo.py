"""Сохранённые карты в PostgreSQL (таблица career_maps). Карта лежит целиком в JSONB."""

from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import ARRAY, DateTime, ForeignKey, Integer, String, UniqueConstraint, select
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, Session, mapped_column

from app.core.db import Base
from app.modules.career_map.ports import SavedMap


class CareerMapRow(Base):
    __tablename__ = "career_maps"
    __table_args__ = (UniqueConstraint("user_id", "version", name="career_maps_user_version"),)

    id: Mapped[UUID] = mapped_column(primary_key=True, default=uuid4)
    user_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    version: Mapped[int] = mapped_column(Integer)
    profession_id: Mapped[str] = mapped_column(String(50))
    skills: Mapped[list[str]] = mapped_column(ARRAY(String(50)))
    content: Mapped[dict[str, object]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class SqlMapRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, saved: SavedMap) -> None:
        self._session.add(
            CareerMapRow(
                user_id=UUID(saved.user_id),
                version=saved.version,
                profession_id=saved.profession_id,
                skills=list(saved.skills),
                content=saved.content,
                created_at=saved.created_at,
            )
        )
        self._session.commit()

    def latest(self, user_id: str) -> SavedMap | None:
        row = self._session.scalar(
            select(CareerMapRow)
            .where(CareerMapRow.user_id == UUID(user_id))
            .order_by(CareerMapRow.version.desc())
            .limit(1)
        )
        if row is None:
            return None
        return SavedMap(
            user_id=str(row.user_id),
            version=row.version,
            profession_id=row.profession_id,
            skills=tuple(row.skills),
            content=row.content,
            created_at=row.created_at,
        )

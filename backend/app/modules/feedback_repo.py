"""Feedback persistence port and its SQLAlchemy implementation."""

from dataclasses import asdict, dataclass
from typing import Protocol

from sqlalchemy import text
from sqlalchemy.orm import Session


@dataclass(frozen=True)
class FeedbackRecord:
    rating: int
    ease: str
    useful: str
    kind: str
    comment: str


class FeedbackRepository(Protocol):
    def add(self, feedback: FeedbackRecord) -> None: ...


class SqlFeedbackRepository:
    def __init__(self, session: Session):
        self._session = session

    def add(self, feedback: FeedbackRecord) -> None:
        self._session.execute(
            text(
                "INSERT INTO feedback (rating, ease, useful, kind, comment) "
                "VALUES (:rating, :ease, :useful, :kind, :comment)"
            ),
            asdict(feedback),
        )
        self._session.commit()

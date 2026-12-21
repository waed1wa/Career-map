"""Anonymous feedback; reading is restricted to database operators."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy.orm import Session

from app.core.db import get_session
from app.modules.feedback_repo import FeedbackRecord, FeedbackRepository, SqlFeedbackRepository

router = APIRouter(tags=["feedback"])


class Feedback(BaseModel):
    rating: Annotated[StrictInt, Field(ge=1, le=5)]
    ease: Literal["yes", "partial", "no"]
    useful: Literal["yes", "partial", "no", "not_tried"]
    kind: Literal["review", "bug"] = "review"
    comment: Annotated[str, Field(max_length=1000)] = ""


def get_feedback_repository(session: Annotated[Session, Depends(get_session)]) -> FeedbackRepository:
    return SqlFeedbackRepository(session)


@router.post("/feedback", status_code=201)
def submit_feedback(
    data: Feedback, repository: Annotated[FeedbackRepository, Depends(get_feedback_repository)]
) -> dict[str, str]:
    repository.add(
        FeedbackRecord(
            rating=data.rating,
            ease=data.ease,
            useful=data.useful,
            kind=data.kind,
            comment=data.comment,
        )
    )
    return {"status": "ok"}

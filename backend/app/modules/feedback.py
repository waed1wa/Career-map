"""Anonymous feedback; reading is restricted to database operators."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StrictInt
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.db import get_session

router = APIRouter(tags=["feedback"])


class Feedback(BaseModel):
    rating: Annotated[StrictInt, Field(ge=1, le=5)]
    ease: Literal["yes", "partial", "no"]
    useful: Literal["yes", "partial", "no", "not_tried"]
    kind: Literal["review", "bug"] = "review"
    comment: Annotated[str, Field(max_length=1000)] = ""


@router.post("/feedback", status_code=201)
def submit_feedback(data: Feedback, session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
    session.execute(
        text(
            "INSERT INTO feedback (rating, ease, useful, kind, comment) "
            "VALUES (:rating, :ease, :useful, :kind, :comment)"
        ),
        data.model_dump(),
    )
    session.commit()
    return {"status": "ok"}

"""Regression tests for the feedback HTTP contract and Repository adapter."""

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.modules.feedback import get_feedback_repository, router
from app.modules.feedback_repo import FeedbackRecord, SqlFeedbackRepository


class MemoryFeedbackRepository:
    def __init__(self) -> None:
        self.records: list[FeedbackRecord] = []

    def add(self, feedback: FeedbackRecord) -> None:
        self.records.append(feedback)


def make_app() -> FastAPI:
    app = FastAPI()
    app.include_router(router, prefix="/api")
    return app


@pytest.fixture
def client_and_repo() -> Iterator[tuple[TestClient, MemoryFeedbackRepository]]:
    app = make_app()
    repository = MemoryFeedbackRepository()
    app.dependency_overrides[get_feedback_repository] = lambda: repository
    with TestClient(app) as client:
        yield client, repository


def test_feedback_creates_anonymous_record(client_and_repo):
    client, repository = client_and_repo
    response = client.post(
        "/api/feedback",
        json={"rating": 5, "ease": "yes", "useful": "partial", "kind": "bug", "comment": "Test"},
    )

    assert response.status_code == 201
    assert response.json() == {"status": "ok"}
    assert repository.records == [FeedbackRecord(5, "yes", "partial", "bug", "Test")]


def test_feedback_default_fields(client_and_repo):
    client, repository = client_and_repo
    response = client.post("/api/feedback", json={"rating": 3, "ease": "no", "useful": "not_tried"})

    assert response.status_code == 201
    assert repository.records == [FeedbackRecord(3, "no", "not_tried", "review", "")]


@pytest.mark.parametrize(
    "changes",
    [
        {"rating": 0},
        {"rating": 6},
        {"rating": True},
        {"rating": "5"},
        {"ease": "invalid"},
        {"useful": "invalid"},
        {"kind": "invalid"},
        {"comment": "a" * 1001},
    ],
)
def test_invalid_feedback_is_not_saved(client_and_repo, changes):
    client, repository = client_and_repo
    payload = {"rating": 5, "ease": "yes", "useful": "yes"}
    response = client.post("/api/feedback", json=payload | changes)

    assert response.status_code == 422
    assert repository.records == []


@pytest.fixture
def feedback_db() -> Iterator[Engine]:
    engine = create_engine("sqlite+pysqlite:///:memory:")
    with engine.begin() as conn:
        conn.execute(
            text(
                "CREATE TABLE feedback (rating INTEGER NOT NULL, ease TEXT NOT NULL, "
                "useful TEXT NOT NULL, kind TEXT NOT NULL, comment TEXT NOT NULL)"
            )
        )
    try:
        yield engine
    finally:
        engine.dispose()


def test_sql_repository_commits_and_preserves_comment(feedback_db):
    record = FeedbackRecord(4, "yes", "partial", "review", "It's a test; SELECT 1")
    with Session(feedback_db) as session:
        SqlFeedbackRepository(session).add(record)
    with Session(feedback_db) as session:
        saved = session.execute(text("SELECT rating, ease, useful, kind, comment FROM feedback")).one()
        assert tuple(saved) == (4, "yes", "partial", "review", record.comment)


def test_dependency_builds_sql_repository(feedback_db):
    with Session(feedback_db) as session:
        repository = get_feedback_repository(session)

        assert isinstance(repository, SqlFeedbackRepository)


def test_feedback_read_endpoint_is_not_exposed(client_and_repo):
    client, repository = client_and_repo

    assert client.get("/api/feedback").status_code == 405
    assert repository.records == []

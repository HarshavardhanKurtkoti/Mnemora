from unittest.mock import Mock
from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import SecretStr
from redis import RedisError
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.config.settings import settings
from src.ingestion.jobs import Job, Worker
from src.migrations import upgrade
from src.retrieval import query_cache


@pytest.fixture
def queue(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'jobs.db'}")
    upgrade(engine)
    upgrade(engine)
    sessions = sessionmaker(engine)
    with sessions.begin() as db:
        db.add(Job(id=uuid4().hex, workspace="alpha", filename="test.txt", status="running",
                   attempts=1, created=0, available=0, payload=b"private"))
    yield sessions
    engine.dispose()


def test_restart_then_retry(queue):
    handler = Mock(side_effect=[RuntimeError("sensitive"), {"chunks_processed": 4}])
    worker = Worker(queue, handler)
    worker.recover()
    worker.step()
    assert 0 < worker.step() <= 4
    with queue.begin() as db:
        job = db.query(Job).one()
        assert job.status == "retrying" and job.payload == b"private"
        job.available = 0
    worker.step()
    assert worker.step() is None
    with queue() as db:
        job = db.query(Job).one()
        assert job.status == "completed" and job.attempts == 3 and job.chunks == 4
        assert job.payload is None and job.error is None
    assert handler.call_args_list[0] == handler.call_args_list[1]


@pytest.mark.parametrize("error,calls", [(HTTPException(422, "Invalid file"), 1),
                                         (RuntimeError("sensitive"), 2)])
def test_failed_job_clears_payload(queue, error, calls):
    handler = Mock(side_effect=error)
    worker = Worker(queue, handler)
    worker.recover()
    for _ in range(calls):
        with queue.begin() as db:
            db.query(Job).one().available = 0
        worker.step()
    assert worker.step() is None and handler.call_count == calls
    with queue() as db:
        job = db.query(Job).one()
        assert job.status == "failed" and job.payload is None and "sensitive" not in job.error


def test_embedding_cache_scope_and_failure(monkeypatch):
    monkeypatch.setattr(settings, "REDIS_URL", SecretStr("redis://localhost"))
    monkeypatch.setattr(settings, "EMBEDDING_CACHE_SECONDS", 300)
    cache = {}
    client = Mock()
    client.get.side_effect = cache.get
    client.setex.side_effect = lambda key, ttl, data: cache.update({key: data})
    monkeypatch.setattr(query_cache, "connection", lambda: client)
    model = Mock(model_name="v1")
    model.embed_query.return_value = [1.0]
    for collection in ("a", "a", "b"):
        assert query_cache.embedding(model, collection, "private") == [1.0]
    assert model.embed_query.call_count == 2
    assert all("private" not in key for key in cache)
    model.model_name = "v2"
    query_cache.embedding(model, "a", "private")
    client.get.side_effect = RedisError()
    assert query_cache.embedding(model, "a", "private") == [1.0]
    assert model.embed_query.call_count == 4

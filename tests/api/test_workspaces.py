from hashlib import sha256
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from langchain_core.embeddings import DeterministicFakeEmbedding
from pydantic import ValidationError
from qdrant_client import QdrantClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.api.controllers import rag_controller as rag
from src.config.database import Base, get_db
from src.config.settings import Settings, WorkspaceKey, settings
from src.main import app
from src.retrieval.vector_store import VectorStoreService


def entry(name, role, key):
    return WorkspaceKey(workspace=name, role=role, digest=sha256(key.encode()).hexdigest())


def bearer(key):
    return {"Authorization": f"Bearer {key}"}


@pytest.fixture
def api(monkeypatch):
    keys = [entry("alpha", "editor", "a"), entry("alpha", "viewer", "view"),
            entry("beta", "editor", "b")]
    monkeypatch.setattr(settings, "WORKSPACE_KEYS", keys)
    vectors = QdrantClient(":memory:")
    monkeypatch.setattr(VectorStoreService, "_connect", staticmethod(lambda: vectors))
    monkeypatch.setattr("src.retrieval.vector_store.get_embedding_model",
                        lambda: DeterministicFakeEmbedding(size=16))
    engine = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)

    def database():
        with Session(engine) as session:
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, database)
    monkeypatch.setitem(app.dependency_overrides, rag.get_reranker,
                        lambda: Mock(rerank=lambda q, docs, **kwargs: docs))
    monkeypatch.setitem(app.dependency_overrides, rag.get_generation,
                        lambda: Mock(generate_answer=lambda q, docs: {"answer": docs[0].page_content}))
    monkeypatch.setattr(rag.telemetry_dispatcher, "emit_query_telemetry", Mock())
    rag._build_index.cache_clear()
    try:
        with TestClient(app) as client:
            yield client
    finally:
        rag._build_index.cache_clear()
        vectors.close()
        engine.dispose()


def test_production_missing_keys_denies_access(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(settings, "WORKSPACE_KEYS", [])
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/api/v1/session").status_code == 503


def test_configuration_rejects_ambiguous_keys():
    with pytest.raises(ValidationError):
        Settings(WORKSPACE_KEYS=[entry("one", "editor", "k"), entry("two", "viewer", "k")])
    with pytest.raises(ValidationError):
        Settings(CORS_ORIGINS=["*"])


@pytest.mark.parametrize("path", ["/metrics", "/ready", "/api/v1/metrics", "/api/v1/documents",
                                  "/api/v1/system/diagnostics", "/api/v1/queries/recent"])
def test_private_read_routes(api, path):
    assert api.get(path).status_code == 401
    assert api.get(path, headers=bearer("unknown")).status_code == 401


def test_authorize_before_parsing_or_loading(api):
    assert api.get("/health").status_code == 200
    assert api.post("/api/v1/query").status_code == 401
    assert api.post("/api/v1/ingest/file", headers=bearer("view")).status_code == 403
    assert rag._build_index.cache_info().currsize == 0
    response = api.get("/api/v1/session", headers=bearer("view"))
    assert response.json()["data"] == {"workspace": "alpha", "role": "viewer", "authenticated": True}
    assert "no-store" in response.headers["cache-control"]
    assert "access-control-allow-origin" not in api.get(
        "/api/v1/session", headers={"Origin": "https://other.invalid"}).headers


def test_two_workspaces_survive_rebuild_without_leaking(api):
    url = "/api/v1/ingest/file"
    for key, content in [("a", b"red passage"), ("b", b"blue passage")]:
        args = {"headers": bearer(key), "files": {"file": ("guide.txt", content)}}
        assert api.post(url, **args).status_code == 200
        assert api.post(url, **args).status_code == 409
    rag._build_index.cache_clear()
    for key, color, other in [("view", "red", "blue"), ("b", "blue", "red")]:
        headers = {**bearer(key), "X-Workspace": "beta"}
        docs = api.get("/api/v1/documents", headers=headers).json()["data"]
        assert len(docs) == 1 and docs[0]["name"] == "guide.txt"
        question = {"query": f"find {color}"}
        response = api.post("/api/v1/query", headers=headers, json=question)
        assert response.json()["data"]["answer"] == f"{color} passage"
        trace = api.post("/api/v1/retrieval/inspect", headers=headers, json=question)
        assert trace.status_code == 200 and other not in trace.text
        for stage in trace.json()["data"]["strategies"].values():
            assert stage[0]["content"] == f"{color} passage"
    for key, color in [("a", "red"), ("b", "blue")]:
        history = api.get("/api/v1/queries/recent", headers=bearer(key)).json()["data"]
        assert [item["query_text"] for item in history] == [f"find {color}"]
        assert "mnemora_queries_total 1\n" in api.get("/metrics", headers=bearer(key)).text
    rag.telemetry_dispatcher.emit_query_telemetry.assert_not_called()


def test_key_rotation_revokes_old_key_without_losing_index(api, monkeypatch):
    result = api.post("/api/v1/ingest/file", headers=bearer("a"),
                      files={"file": ("rotate.txt", b"Persist this entry.")})
    assert result.status_code == 200
    monkeypatch.setattr(settings, "WORKSPACE_KEYS", [entry("alpha", "editor", "new")])
    assert api.get("/api/v1/documents", headers=bearer("a")).status_code == 401
    docs = api.get("/api/v1/documents", headers=bearer("new")).json()["data"]
    assert docs[0]["name"] == "rotate.txt"


def test_concurrent_requests_keep_their_workspace(api):
    from concurrent.futures import ThreadPoolExecutor

    for key in ("a", "b"):
        response = api.post("/api/v1/ingest/file", headers=bearer(key),
                            files={"file": (f"{key}.txt", b"Parallel requests")})
        assert response.status_code == 200

    def read(key):
        response = api.get("/api/v1/documents", headers=bearer(key))
        return [doc["name"] for doc in response.json()["data"]]

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert list(pool.map(read, "ab" * 8)) == [["a.txt"], ["b.txt"]] * 8


def test_job_permissions_and_duplicate_admission(api):
    url = "/api/v1/ingest/jobs"
    files = {"file": ("queued.txt", b"private upload")}
    assert api.post(url, headers=bearer("view"), files=files).status_code == 403
    response = api.post(url, headers=bearer("a"), files=files)
    assert response.status_code == 202 and "private upload" not in response.text
    job = response.json()["data"]
    assert job["status"] == "queued"
    assert api.post(url, headers=bearer("a"), files=files).status_code == 409
    assert api.get(url, headers=bearer("b")).json()["data"] == []
    detail = url + "/" + job["id"]
    assert api.get(detail, headers=bearer("b")).status_code == 404
    assert api.get(detail, headers=bearer("view")).json()["data"] == job


def test_replay_and_stream(api):
    import json
    from uuid import uuid4
    from src.ingestion.jobs import process

    args = ("alpha", "guide.txt", b"red passage", uuid4().hex)
    assert process(*args)["chunks_processed"] == 1
    rag._build_index.cache_clear()
    assert process(*args)["chunks_processed"] == 1
    headers = bearer("view")
    response = api.post("/api/v1/query", headers=headers, json={"query": "red", "stream": True})
    events = [json.loads(line) for line in response.iter_lines()]
    assert [e["name"] for e in events[:-1]] == ["retrieval", "reranking", "generation"]
    assert events[-1]["data"]["answer"] == "red passage"
    assert len(api.get("/api/v1/queries/recent", headers=headers).json()["data"]) == 1
    assert api.get("/api/v1/queries/recent", headers=bearer("b")).json()["data"] == []


def test_shared_query_limit_is_workspace_scoped(api, monkeypatch):
    from src.api import access as auth

    monkeypatch.setattr(auth, "limits", auth.MinuteLimit())
    monkeypatch.setattr(settings, "QUERY_LIMIT_PER_MINUTE", 1)
    assert api.post("/api/v1/query", headers=bearer("a")).status_code == 422
    blocked = api.post("/api/v1/retrieval/inspect", headers=bearer("view"))
    assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0
    assert api.post("/api/v1/query", headers=bearer("b")).status_code == 422


def test_followup_uses_explicit_questions_only(api, monkeypatch):
    import json

    headers = bearer("view")
    for key, content in [("a", b"alpha policy"), ("b", b"beta policy")]:
        assert api.post("/api/v1/ingest/file", headers=bearer(key),
                        files={"file": ("policy.txt", content)}).status_code == 200
    generation = Mock()
    generation.generate_answer.return_value = {"answer": "Test", "citations": []}
    monkeypatch.setitem(app.dependency_overrides, rag.get_generation, lambda: generation)
    index = rag.collection_index("rag_ws_alpha")
    search = Mock(wraps=index.search_with_counts)
    monkeypatch.setattr(index, "search_with_counts", search)
    prior = ["What are the plans?", "What about enterprise?"]
    current = "What is the limit?"
    body = {"query": current, "previous_questions": prior, "stream": True}
    response = api.post("/api/v1/query", headers=headers, json=body)
    data = json.loads(response.text.splitlines()[-1])["data"]
    expanded = " ".join([*prior, current])
    search.assert_called_once_with(expanded)
    assert data["retrieval"]["search_text"] == expanded
    assert data["retrieval"]["context_turns"] == 2
    question, docs = generation.generate_answer.call_args.args
    assert json.loads(question.split("\n", 1)[1]) == {"prior_questions": prior, "current_question": current}
    assert [d.page_content for d in docs] == ["alpha policy"]
    history = api.get("/api/v1/queries/recent", headers=headers).json()["data"]
    assert [item["query_text"] for item in history] == [current]
    for key in ("a", "b"):
        result = api.post("/api/v1/query", headers=bearer(key), json={"query": current}).json()["data"]
        assert result["retrieval"]["context_turns"] == 0
        assert generation.generate_answer.call_args.args[0] == current


@pytest.mark.parametrize("previous", [[" "], ["a", "b", "c"], ["a" * 321], [{"role": "assistant"}]])
def test_invalid_followup_context(api, previous):
    res = api.post("/api/v1/query", headers=bearer("a"),
                   json={"query": "What next?", "previous_questions": previous})
    assert res.status_code == 422


def test_followup_length_budget():
    assert len(rag.QueryRequest(query="q" * 4094, previous_questions=[" x "]).search_text) == 4096
    with pytest.raises(ValidationError):
        rag.QueryRequest(query="q" * 4095, previous_questions=["x"])

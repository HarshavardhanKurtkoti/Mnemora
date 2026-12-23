from unittest.mock import Mock, patch

import pytest
from fastapi.testclient import TestClient
from langchain_core.documents import Document
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.api.controllers import rag_controller as rag
from src.api.controllers.metrics_controller import get_prometheus_metrics
from src.api.models import QueryHistory
from src.config.database import Base, build_engine
from src.config.settings import settings
from src.generation.llm import GenerationService
from src.main import app
from src.retrieval.vector_store import VectorStoreService

client = TestClient(app)


def test_liveness_is_cheap_and_readiness_fails_closed():
    with patch("src.main.engine.connect", side_effect=RuntimeError("private detail")) as connect:
        assert client.get("/health").status_code == 200
        connect.assert_not_called()
        response = client.get("/ready")
        assert response.status_code == 503
        assert "private detail" not in response.text


def test_production_cannot_use_temporary_stores_or_mock(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setattr(settings, "QDRANT_URL", None)
    monkeypatch.setattr(settings, "LLM_PROVIDER", "local")
    for url in (None, "sqlite:///:memory:"):
        with pytest.raises(RuntimeError):
            build_engine(url)
    with pytest.raises(RuntimeError):
        VectorStoreService()
    with pytest.raises(RuntimeError):
        GenerationService()


def test_no_remote_fallback(monkeypatch):
    monkeypatch.setattr(settings, "QDRANT_URL", "https://example.invalid")
    with patch("src.retrieval.vector_store.QdrantClient", side_effect=ConnectionError) as factory:
        with pytest.raises(ConnectionError):
            VectorStoreService()
        factory.assert_called_once()


def test_shared_index_recovered_after_restart():
    passage = Document(page_content="evidence", metadata={"chunk_id": "guide_0"})
    vector = Mock()
    vector.stored_documents.return_value = [passage]
    vector.search.return_value = [passage]
    rag._build_index.cache_clear()
    try:
        with patch.object(rag, "VectorStoreService", return_value=vector):
            search = rag.get_hybrid_search()
            assert search.vector_store is rag.get_vector_store()
            assert search.bm25_store is rag.get_bm25_store()
            assert search.search_with_counts("evidence") == ([passage], 1, 1)
            vector.stored_documents.assert_called_once()
    finally:
        rag._build_index.cache_clear()


def test_observed_metrics_only():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        body = get_prometheus_metrics(db).body.decode()
        assert "mnemora_queries_total 0" in body
        assert "mnemora_ragas_metric" not in body
        assert "mnemora_query_latency_ms" not in body
        db.add_all(QueryHistory(latency_ms=x) for x in [10, 30])
        db.commit()
        body = get_prometheus_metrics(db).body.decode()
        assert 'mnemora_query_latency_ms{stat="avg"} 20.0' in body
        assert 'mnemora_query_latency_ms{stat="p95"} 30.0' in body
    assert client.post("/api/v1/evaluation/run").status_code == 404


def test_upload_then_recover_with_real_qdrant(monkeypatch):
    from langchain_core.embeddings import DeterministicFakeEmbedding
    from qdrant_client import QdrantClient

    store = QdrantClient(":memory:")
    monkeypatch.setattr(VectorStoreService, "_connect", staticmethod(lambda: store))
    monkeypatch.setattr("src.retrieval.vector_store.get_embedding_model",
                        lambda: DeterministicFakeEmbedding(size=16))
    rag._build_index.cache_clear()
    try:
        url = "/api/v1/ingest/file"
        assert client.post(url, files={"file": ("bad.exe", b"no")}).status_code == 415
        response = client.post(url, files={"file": ("demo.md", b"# Intro\nHello world")})
        assert response.status_code == 200
        assert response.json()["data"]["chunks_processed"] == 1
        assert response.json()["data"]["tokens_processed"] > 0
        for _ in range(2):
            docs, dense, sparse = rag.get_hybrid_search().search_with_counts("Hello")
            assert (dense, sparse) == (1, 1)
            assert docs[0].metadata["chunk_id"] == "demo.md_0"
            rag._build_index.cache_clear()
        assert client.get("/ready").status_code == 200
    finally:
        rag._build_index.cache_clear()
        store.close()

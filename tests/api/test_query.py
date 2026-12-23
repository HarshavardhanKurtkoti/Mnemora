import pytest
from fastapi.testclient import TestClient
from src.main import app
from src.api.controllers.rag_controller import get_hybrid_search, get_reranker, get_generation

client = TestClient(app)

@pytest.fixture(autouse=True)
def isolate_query_dependencies(monkeypatch):
    for dependency in (get_hybrid_search, get_reranker, get_generation):
        monkeypatch.setitem(app.dependency_overrides, dependency, lambda: None)


def test_empty_query():
    response = client.post("/api/v1/query", json={"query": "   "})
    assert response.status_code == 400
    res_data = response.json()
    msg = res_data.get("message") or res_data.get("detail", "")
    assert "Empty query provided" in msg

def test_missing_query():
    response = client.post("/api/v1/query", json={})
    assert response.status_code == 422 # Pydantic validation error

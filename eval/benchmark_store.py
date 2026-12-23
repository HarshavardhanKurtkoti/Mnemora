"""Build clean benchmark indexes without reading or modifying application data."""
from pathlib import Path

from qdrant_client import QdrantClient

from src.ingestion.chunking import ChunkingService
from src.ingestion.loaders import DocumentLoaderService
from src.retrieval.bm25_search import BM25SearchService
from src.retrieval.hybrid_search import HybridSearchService
from src.retrieval.vector_store import VectorStoreService


def build_benchmark_store(dataset):
    corpus = Path(__file__).resolve().parents[1] / "docs" / "corpus"
    chunks = []
    for path in sorted(corpus.glob("*.md")):
        docs = DocumentLoaderService.load_markdown(str(path))
        chunks.extend(ChunkingService.chunk_documents(docs))
    if not chunks:
        raise ValueError("No benchmark passages found")
    expected = {key for row in dataset for key in row["expected_chunks"]}
    missing = expected - {chunk.metadata["chunk_id"] for chunk in chunks}
    if missing:
        raise ValueError(f"Unknown reference passages: {sorted(missing)}")
    vector = VectorStoreService(client=QdrantClient(":memory:"))
    sparse = BM25SearchService()
    vector.add_documents(chunks)
    sparse.add_documents(chunks)
    return HybridSearchService(vector, sparse)

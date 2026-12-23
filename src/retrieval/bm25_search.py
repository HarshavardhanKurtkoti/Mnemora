from threading import Lock

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from src.config.settings import settings


class BM25SearchService:
    """Single-worker keyword index rebuilt from the canonical vector payloads."""

    def __init__(self):
        self._lock = Lock()
        self._snapshot = ([], None)

    def add_documents(self, documents: list[Document]):
        if not documents:
            return
        with self._lock:
            combined = self._snapshot[0] + documents
            tokens = [doc.page_content.lower().split(" ") for doc in combined]
            # Publish the scorer and matching documents together for concurrent readers.
            self._snapshot = (combined, BM25Okapi(tokens))

    def search(self, query: str, top_k: int | None = None) -> list[Document]:
        documents, scorer = self._snapshot
        if scorer is None:
            return []
        return scorer.get_top_n(query.lower().split(" "), documents, n=top_k or settings.TOP_K_BM25)

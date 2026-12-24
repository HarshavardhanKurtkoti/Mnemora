import re
from threading import Lock

from langchain_core.documents import Document
from rank_bm25 import BM25Okapi

from src.config.settings import settings


def tokenize(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


def keywords(doc: Document) -> list[str]:
    headings = [str(value) for key, value in doc.metadata.items() if key.startswith("Header ")]
    return tokenize(" ".join([*headings, doc.page_content]))


class BM25SearchService:
    """Single-worker keyword index rebuilt from the canonical vector payloads."""

    def __init__(self):
        self._lock = Lock()
        self._snapshot = ([], None, {})
        self.ingest_lock = Lock()

    def add_documents(self, documents: list[Document]):
        if not documents:
            return
        with self._lock:
            combined = self._snapshot[0] + documents
            tokens = [keywords(doc) for doc in combined]
            # Publish the scorer and matching documents together for concurrent readers.
            catalog = {}
            for doc in combined:
                meta = doc.metadata
                name = meta.get("source") or meta.get("document_id") or "Unknown"
                item = catalog.setdefault(name, {
                    "name": name, "chunks": 0, "tokens": 0,
                    "size_bytes": meta.get("size_bytes"), "indexed_at": meta.get("indexed_at"),
                })
                item["chunks"] += 1
                item["tokens"] += meta.get("token_count", 0)
            self._snapshot = (combined, BM25Okapi(tokens) if any(tokens) else None, catalog)

    def catalog(self):
        return list(self._snapshot[2].values())

    def contains(self, name: str) -> bool:
        return name in self._snapshot[2]

    def completed(self, name, job_id, count):
        documents, _, catalog = self._snapshot
        return catalog[name]["chunks"] == count and all(
            doc.metadata.get("job_id") == job_id for doc in documents if doc.metadata.get("source") == name
        )

    def overview(self):
        docs = self.catalog()
        return {
            "documents_indexed": len(docs),
            "chunks_stored": sum(d["chunks"] for d in docs),
            "tokens_total": sum(d["tokens"] for d in docs),
        }

    def search(self, query: str, top_k: int | None = None) -> list[Document]:
        documents, scorer, _ = self._snapshot
        terms = tokenize(query)
        if scorer is None or not terms:
            return []
        return scorer.get_top_n(terms, documents, n=top_k or settings.TOP_K_BM25)

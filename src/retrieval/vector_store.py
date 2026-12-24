from uuid import UUID, uuid5
from typing import List
from langchain_core.documents import Document
from langchain_qdrant import QdrantVectorStore
from qdrant_client import QdrantClient
from src.retrieval.query_cache import embedding
from src.retrieval.embeddings import get_embedding_model
from src.config.settings import settings

class VectorStoreService:
    def __init__(self, client=None, *, collection_name="rag_documents"):
        self.client = client if client is not None else self._connect()
        client = self.client
        self.embeddings = get_embedding_model()
        # Ensure collection exists
        self.collection_name = collection_name
        if not client.collection_exists(collection_name=collection_name):
            dummy_vector = self.embeddings.embed_query("dummy")
            vector_size = len(dummy_vector)
            from qdrant_client.http import models as qdrant_models
            client.create_collection(
                collection_name=collection_name,
                vectors_config=qdrant_models.VectorParams(
                    size=vector_size,
                    distance=qdrant_models.Distance.COSINE
                )
            )
            
        self.db = QdrantVectorStore(
            client=client,
            collection_name=collection_name,
            embedding=self.embeddings,
        )
        
    def add_documents(self, documents: List[Document], *, job_id=None):
        if job_id:
            # One upsert for a bounded upload. A replay writes the same point IDs.
            ids = [str(uuid5(UUID(job_id), str(i))) for i in range(len(documents))]
            self.db.add_documents(documents, ids=ids, batch_size=len(documents))
        else:
            self.db.add_documents(documents)
        
    def search(self, query: str, top_k: int = None) -> List[Document]:
        k = top_k or settings.TOP_K_VECTOR
        vector = embedding(self.embeddings, self.collection_name, query)
        return self.db.similarity_search_by_vector(vector, k=k)

    @staticmethod
    def _connect():
        if settings.QDRANT_URL:
            return QdrantClient(
                url=settings.QDRANT_URL, api_key=settings.QDRANT_API_KEY, timeout=4
            )
        elif settings.production or settings.QDRANT_API_KEY:
            raise RuntimeError("QDRANT_URL is required for persistent storage")
        else:
            return QdrantClient(":memory:")

    def stored_documents(self):
        """Read passages in batches without downloading embeddings."""
        offset = None
        while True:
            points, offset = self.client.scroll(
                collection_name=self.collection_name, offset=offset, limit=128,
                with_payload=True, with_vectors=False,
            )
            for point in points:
                payload = point.payload or {}
                if payload.get("page_content"):
                    yield Document(
                        page_content=payload["page_content"],
                        metadata=payload.get("metadata") or {},
                    )
            if offset is None:
                break

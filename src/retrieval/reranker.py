from typing import List
from langchain_core.documents import Document
from fastembed.rerank.cross_encoder import TextCrossEncoder
from src.config.settings import settings
import warnings

# Filter warnings for cleaner output
warnings.filterwarnings("ignore", category=UserWarning)

class ReRankerService:
    _model_instance = None
    
    def __init__(self):
        # Load the cross-encoder locally only once.
        if ReRankerService._model_instance is None:
            ReRankerService._model_instance = TextCrossEncoder(model_name="Xenova/ms-marco-MiniLM-L-6-v2")
        self.model = ReRankerService._model_instance

    def rerank(self, query: str, documents: List[Document], top_k: int = None) -> List[Document]:
        if not documents:
            return []
            
        k = top_k or settings.FINAL_TOP_K_AFTER_RERANK

        scores = self.model.rerank(query, [doc.page_content for doc in documents])
        ranked = sorted(zip(documents, scores, strict=True), key=lambda pair: pair[1], reverse=True)
        # The BM25 snapshot is shared by simultaneous requests. Scores belong to one query.
        return [
            doc.model_copy(update={"metadata": {**doc.metadata, "relevance_score": float(score)}})
            for doc, score in ranked[:k]
        ]

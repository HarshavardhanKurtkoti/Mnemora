from unittest.mock import patch
from langchain_core.documents import Document
from src.retrieval.hybrid_search import HybridSearchService

@patch("src.retrieval.hybrid_search.VectorStoreService")
@patch("src.retrieval.hybrid_search.BM25SearchService")
def test_rrf_fusion(mock_bm25, mock_vector):
    service = HybridSearchService()
    
    # Mock some vector results
    v_results = [
        Document(page_content="A", metadata={"chunk_id": "c1"}),
        Document(page_content="B", metadata={"chunk_id": "c2"})
    ]
    
    # Mock some bm25 results
    b_results = [
        Document(page_content="B", metadata={"chunk_id": "c2"}),
        Document(page_content="C", metadata={"chunk_id": "c3"})
    ]
    
    # c2 is in both, should rank highest
    fused = service.rrf_fusion(v_results, b_results, k=60)
    
    assert len(fused) == 3
    assert fused[0].metadata["chunk_id"] == "c2"


def test_heading_and_punctuation_search():
    from src.retrieval.bm25_search import BM25SearchService

    index = BM25SearchService()
    index.add_documents([
        Document(page_content="Thirty days.", metadata={"Header 2": "Refunds"}),
        Document(page_content="Events sent to Kafka."),
        Document(page_content="Catalog"),
    ])
    assert index.search("REFUNDS?", 1)[0].page_content == "Thirty days."
    assert index.search("Kafka!", 1)[0].page_content == "Events sent to Kafka."
    assert index.search("!!!") == []


def test_reranker_keeps_query_scores_private():
    from unittest.mock import Mock
    from src.retrieval.reranker import ReRankerService

    service = ReRankerService.__new__(ReRankerService)
    service.model = Mock()
    service.model.rerank.side_effect = [[2.0], [-3.0]]
    original = Document(page_content="Shared passage")
    first = service.rerank("first", [original])
    second = service.rerank("second", [original])
    assert first[0].metadata["relevance_score"] == 2.0
    assert second[0].metadata["relevance_score"] == -3.0
    assert "relevance_score" not in original.metadata

import pytest
from langchain_core.documents import Document
from eval.retrieval_eval import calculate_metrics

def test_calculate_metrics():
    # Setup dummy docs
    docs = [
        Document(page_content="A", metadata={"chunk_id": "c1"}),
        Document(page_content="B", metadata={"chunk_id": "c2"}),
        Document(page_content="C", metadata={"chunk_id": "c3"}),
        Document(page_content="D", metadata={"chunk_id": "c4"}),
        Document(page_content="E", metadata={"chunk_id": "c5"}),
    ]
    
    # Hit at rank 1, missing others
    res = calculate_metrics(docs, ["c1", "c9"], k=5)
    assert res["hit_rate"] == 1
    assert res["recall"] == 0.5  # 1 out of 2 found
    assert res["mrr"] == 1.0     # rank 1
    
    # Hit at rank 3
    res2 = calculate_metrics(docs, ["c3"], k=5)
    assert res2["hit_rate"] == 1
    assert res2["recall"] == 1.0
    assert res2["mrr"] == 1/3
    
    # No hit
    res3 = calculate_metrics(docs, ["c9"], k=5)
    assert res3["hit_rate"] == 0
    assert res3["recall"] == 0.0
    assert res3["mrr"] == 0.0
    
    # Limit K
    res4 = calculate_metrics(docs, ["c5"], k=2)
    assert res4["hit_rate"] == 0 # c5 is at index 4, so it's not in top 2


def test_evidence_screen_separates_false_rejections_and_acceptances():
    from eval.retrieval_eval import evidence_report

    cases = [
        {"id": "a", "answerable": True, "score": 0.0},
        {"id": "b", "answerable": True, "score": None},
        {"id": "c", "answerable": False, "score": 1.0},
        {"id": "d", "answerable": False, "score": -1.0},
    ]
    report = evidence_report(cases, 0.0)
    assert report["false_rejections"] == ["b"]
    assert report["false_acceptances"] == ["c"]
    assert report["answerable_pass_rate"] == report["no_answer_rejection_rate"] == 0.5
    with pytest.raises(ValueError):
        evidence_report(cases[:2], 0.0)


def test_reference_dataset():
    from eval.retrieval_eval import load_dataset
    from src.generation.llm import ABSTENTION

    dataset = load_dataset()
    assert len({row["id"] for row in dataset}) == len(dataset) == 60
    assert sum(bool(row["expected_chunks"]) for row in dataset) == 50
    for row in dataset:
        reference = row["expected_answer"]
        assert reference.strip() and "Auto-generated question" not in reference
        assert (reference == ABSTENTION) == (row["category"] == "no_answer")


def test_regression_gate_rejects_low_recall_and_missing_questions():
    from eval.retrieval_eval import check_quality

    report = {"scored": 50, "evidence": {"unanswerable": 10}, "retrieval": {
        name: {"metrics": {"recall@5": 0.96, "mrr@10": 0.90}}
        for name in ["BM25", "Hybrid + Reranker"]
    }}
    check_quality(report)
    report["scored"] = 49
    with pytest.raises(ValueError):
        check_quality(report)
    report["scored"] = 50
    report["retrieval"]["Hybrid + Reranker"]["metrics"]["recall@5"] = 0.87
    with pytest.raises(ValueError):
        check_quality(report)

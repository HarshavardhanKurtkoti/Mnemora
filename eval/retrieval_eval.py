import json
import os
import sys
import time
import numpy as np
from collections import defaultdict
from pathlib import Path

# Add root directory to python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from eval.benchmark_store import build_benchmark_store
from src.retrieval.reranker import ReRankerService


def load_dataset():
    path = os.path.join(os.path.dirname(__file__), "dataset.json")
    with open(path, "r") as f:
        return json.load(f)

def calculate_metrics(results, expected_chunks, k):
    """Calculate HitRate@K, Recall@K, MRR@K."""
    if not expected_chunks:
        return None
        
    retrieved_chunks = [doc.metadata.get("chunk_id") for doc in results[:k]]
    
    # HitRate@K
    hit = any(chunk in retrieved_chunks for chunk in expected_chunks)
    
    # Recall@K
    hits = sum(1 for chunk in expected_chunks if chunk in retrieved_chunks)
    recall = hits / len(expected_chunks)
    
    # MRR@K
    mrr = 0.0
    for i, chunk in enumerate(retrieved_chunks):
        if chunk in expected_chunks:
            mrr = 1.0 / (i + 1)
            break
            
    return {"hit_rate": int(hit), "recall": recall, "mrr": mrr}

def summarize(rows):
    def mean_metrics(group):
        return {name: float(np.mean([row["metrics"][name] for row in group]))
                for name in group[0]["metrics"]}

    latency = np.array([row["seconds"] for row in rows]) * 1000
    return {
        "metrics": mean_metrics(rows),
        "latency": {"mean_ms": float(latency.mean()), **{
            f"p{p}_ms": float(np.percentile(latency, p)) for p in (50, 95, 99)
        }},
        "by_category": {
            category: mean_metrics([row for row in rows if row["category"] == category])
            for category in sorted({row["category"] for row in rows})
        },
    }


def evidence_report(cases, threshold):
    # A decision about sending context to generation is distinct from final answer quality.
    positive = [case for case in cases if case["answerable"]]
    negative = [case for case in cases if not case["answerable"]]
    if not positive or not negative:
        raise ValueError("Both answerable and no-answer cases are required")

    def passes(case):
        return case["score"] is not None and case["score"] >= threshold

    return {
        "threshold": threshold,
        "answerable": len(positive),
        "unanswerable": len(negative),
        "answerable_pass_rate": sum(map(passes, positive)) / len(positive),
        "no_answer_rejection_rate": sum(not passes(c) for c in negative) / len(negative),
        "false_rejections": [c["id"] for c in positive if not passes(c)],
        "false_acceptances": [c["id"] for c in negative if passes(c)],
    }


def evaluate_retrieval():
    dataset = load_dataset()
    hybrid = build_benchmark_store(dataset)
    reranker = ReRankerService()
    rows = defaultdict(list)
    cases = []
    for item in dataset:
        query, expected = item["question"], item["expected_chunks"]
        if bool(expected) == (item["category"] == "no_answer"):
            raise ValueError(f"Inconsistent evidence label for {item['id']}")
        start = time.perf_counter()
        vector = hybrid.vector_store.search(query, top_k=10)
        dense_end = time.perf_counter()
        lexical = hybrid.bm25_store.search(query, top_k=10)
        sparse_end = time.perf_counter()
        fused = hybrid.rrf_fusion(vector, lexical)
        fusion_end = time.perf_counter()
        ranked = reranker.rerank(query, fused, top_k=10)
        end = time.perf_counter()
        cases.append({"id": item["id"], "answerable": bool(expected),
                      "score": ranked[0].metadata["relevance_score"] if ranked else None})
        if not expected:
            continue
        for name, docs, elapsed in (
            ("Vector Search", vector, dense_end - start),
            ("BM25", lexical, sparse_end - dense_end),
            ("Hybrid RRF", fused, fusion_end - start),
            ("Hybrid + Reranker", ranked, end - start),
        ):
            five = calculate_metrics(docs, expected, 5)
            ten = calculate_metrics(docs, expected, 10)
            rows[name].append({
                "category": item["category"], "seconds": elapsed,
                "metrics": {"hit_rate@5": five["hit_rate"], "recall@5": five["recall"],
                            "recall@10": ten["recall"], "mrr@10": ten["mrr"]},
            })

    report = {
        "retrieval": {name: summarize(group) for name, group in rows.items()},
        "commit": os.getenv("GITHUB_SHA"),
        "scored": sum(c["answerable"] for c in cases),
        "evidence": evidence_report(cases, 0.0),
        "cases": cases,
    }
    for name, result in report["retrieval"].items():
        print(name, result["metrics"], "P95 ms", round(result["latency"]["p95_ms"], 1))
    print("Evidence screen", report["evidence"])
    output = Path(__file__).parent / "results" / "retrieval-latest.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
    return report


def check_quality(report):
    """Regression tolerances for the versioned local benchmark only."""
    if report["scored"] != 50 or report["evidence"]["unanswerable"] != 10:
        raise ValueError("Expected 50 answerable and 10 no-answer cases")
    for name, recall, mrr in (("BM25", 0.90, 0.82), ("Hybrid + Reranker", 0.94, 0.87)):
        scores = report["retrieval"][name]["metrics"]
        if not (scores["recall@5"] >= recall and scores["mrr@10"] >= mrr):
            raise ValueError(f"{name} regression. Require Recall@5 >= {recall} and MRR@10 >= {mrr}")


if __name__ == "__main__":
    report = evaluate_retrieval()
    if "--check" in sys.argv:
        check_quality(report)

"""Paired baseline and contextual retrieval, with the same index and model."""
import json
from pathlib import Path
from statistics import mean

from eval.benchmark_store import build_benchmark_store
from eval.retrieval_eval import calculate_metrics
from src.retrieval.followup import SearchTurn
from src.retrieval.reranker import ReRankerService


def evaluate():
    pairs = json.loads(Path(__file__).with_suffix(".json").read_text())
    index = build_benchmark_store([{"expected_chunks": [key]} for _, _, key in pairs])
    reranker = ReRankerService()
    cases = []
    for previous, current, key in pairs:
        case = {"expected": key, "question": current}
        for mode, history in (("standalone", []), ("followup", [previous])):
            text = SearchTurn(query=current, previous_questions=history).search_text
            ranked = reranker.rerank(text, index.search(text), top_k=5)
            case[mode] = calculate_metrics(ranked, [key], 5)
        cases.append(case)
    results = {mode: {metric: mean(c[mode][metric] for c in cases)
                      for metric in ("recall", "mrr")} for mode in ("standalone", "followup")}
    output = Path(__file__).parent / "results" / "followups-latest.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({"metrics_at_5": results, "cases": cases}, indent=2))
    print(len(cases), results)


if __name__ == "__main__":
    evaluate()

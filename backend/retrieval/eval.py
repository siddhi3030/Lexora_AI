"""
Retrieval eval harness (docs/project-context/07_EVAL_SUITE.md's retrieval
row: Recall@k, MRR, nDCG). Runs the real gold query set against three
real pipelines — dense-only, lexical-only, and the full hybrid+rerank
pipeline — against the real database, not a mock.

Run with: `uv run python -m retrieval.eval` from backend/.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from sqlalchemy.orm import Session

from ingestion.db import get_session
from retrieval.dense import dense_search
from retrieval.gold_queries import GOLD_QUERIES, GoldQuery
from retrieval.lexical import lexical_search
from retrieval.pipeline import hybrid_search

K = 5  # Recall@K and nDCG@K cutoff — matches hybrid_search's default top_k.


@dataclass
class QueryMetrics:
    query: str
    exact_term_heavy: bool
    hit_at_k: bool
    reciprocal_rank: float
    """1/rank of the first relevant chunk found within the top K, else 0."""
    ndcg: float
    ranked_chunk_ids: list[str]


@dataclass
class AggregateMetrics:
    recall_at_k: float
    mrr: float
    ndcg: float
    n: int


def _dcg(relevances: list[int]) -> float:
    return sum(rel / math.log2(idx + 2) for idx, rel in enumerate(relevances))


def _score_ranking(gold: GoldQuery, ranked_chunk_ids: list[str]) -> QueryMetrics:
    relevant = set(gold.relevant_chunk_ids)
    top_k = ranked_chunk_ids[:K]

    relevances = [1 if cid in relevant else 0 for cid in top_k]
    hit = any(relevances)

    rr = 0.0
    for rank, cid in enumerate(top_k, start=1):
        if cid in relevant:
            rr = 1.0 / rank
            break

    dcg = _dcg(relevances)
    ideal_relevances = [1] * min(len(relevant), K) + [0] * max(0, K - len(relevant))
    idcg = _dcg(ideal_relevances)
    ndcg = (dcg / idcg) if idcg > 0 else 0.0

    return QueryMetrics(
        query=gold.query,
        exact_term_heavy=gold.exact_term_heavy,
        hit_at_k=hit,
        reciprocal_rank=rr,
        ndcg=ndcg,
        ranked_chunk_ids=top_k,
    )


def _aggregate(rows: list[QueryMetrics]) -> AggregateMetrics:
    n = len(rows)
    if n == 0:
        return AggregateMetrics(0.0, 0.0, 0.0, 0)
    return AggregateMetrics(
        recall_at_k=sum(r.hit_at_k for r in rows) / n,
        mrr=sum(r.reciprocal_rank for r in rows) / n,
        ndcg=sum(r.ndcg for r in rows) / n,
        n=n,
    )


def run_dense_only(session: Session, gold: GoldQuery) -> QueryMetrics:
    hits = dense_search(session, gold.query, k=K, state=gold.state)
    return _score_ranking(gold, [h.chunk_id for h in hits])


def run_lexical_only(session: Session, gold: GoldQuery) -> QueryMetrics:
    hits = lexical_search(session, gold.query, k=K, state=gold.state)
    return _score_ranking(gold, [h.chunk_id for h in hits])


def run_hybrid(session: Session, gold: GoldQuery) -> QueryMetrics:
    response = hybrid_search(session, gold.query, top_k=K, state=gold.state)
    return _score_ranking(gold, [r.chunk_id for r in response.results])


def run_eval() -> dict[str, dict[str, AggregateMetrics]]:
    """
    Returns {pipeline_name: {"all": AggregateMetrics, "exact_term_heavy": ..., "natural": ...}}
    """
    session = get_session()
    try:
        pipelines = {
            "dense_only": run_dense_only,
            "lexical_only": run_lexical_only,
            "hybrid": run_hybrid,
        }
        results: dict[str, dict[str, AggregateMetrics]] = {}

        for name, fn in pipelines.items():
            rows = [fn(session, g) for g in GOLD_QUERIES]
            exact = [r for r in rows if r.exact_term_heavy]
            natural = [r for r in rows if not r.exact_term_heavy]
            results[name] = {
                "all": _aggregate(rows),
                "exact_term_heavy": _aggregate(exact),
                "natural": _aggregate(natural),
            }
        return results
    finally:
        session.close()


def _print_report(results: dict[str, dict[str, AggregateMetrics]]) -> None:
    for pipeline_name, buckets in results.items():
        print(f"\n=== {pipeline_name} ===")
        for bucket_name, m in buckets.items():
            print(
                f"  {bucket_name:18} n={m.n:2}  Recall@{K}={m.recall_at_k:.3f}  "
                f"MRR={m.mrr:.3f}  nDCG@{K}={m.ndcg:.3f}"
            )


if __name__ == "__main__":
    results = run_eval()
    _print_report(results)

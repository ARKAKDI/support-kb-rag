"""Retrieval evals: recall@k, MRR and nDCG over labelled queries."""

from __future__ import annotations

import json
import math
import time
from dataclasses import dataclass, field
from pathlib import Path

from .pipeline import Pipeline


@dataclass
class Query:
    id: str
    split: str
    query: str
    relevant: list[str]
    tags: list[str] = field(default_factory=list)


def load_queries(path: str | Path, split: str | None = None) -> list[Query]:
    rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    queries = [Query(**r) for r in rows]
    return [q for q in queries if split in (None, "all", q.split)]


def recall_at(ranked: list[str], relevant: list[str], k: int) -> float:
    return len(set(ranked[:k]) & set(relevant)) / len(relevant)


def reciprocal_rank(ranked: list[str], relevant: list[str], k: int = 10) -> float:
    for i, cid in enumerate(ranked[:k], start=1):
        if cid in relevant:
            return 1.0 / i
    return 0.0


def ndcg_at(ranked: list[str], relevant: list[str], k: int = 10) -> float:
    dcg = sum(1.0 / math.log2(i + 1) for i, cid in enumerate(ranked[:k], start=1) if cid in relevant)
    ideal = sum(1.0 / math.log2(i + 1) for i in range(1, min(len(relevant), k) + 1))
    return dcg / ideal


METRICS = ("hit@1", "recall@3", "recall@5", "mrr@10", "ndcg@10")


def score_query(ranked: list[str], relevant: list[str]) -> dict[str, float]:
    return {
        "hit@1": 1.0 if ranked[:1] and ranked[0] in relevant else 0.0,
        "recall@3": recall_at(ranked, relevant, 3),
        "recall@5": recall_at(ranked, relevant, 5),
        "mrr@10": reciprocal_rank(ranked, relevant),
        "ndcg@10": ndcg_at(ranked, relevant),
    }


@dataclass
class RunResult:
    spec: str
    metrics: dict[str, float]
    per_query: list[dict]
    ms_per_query: float


def evaluate(pipeline: Pipeline, queries: list[Query], k: int = 10) -> RunResult:
    per_query, totals = [], {m: 0.0 for m in METRICS}
    start = time.perf_counter()
    for q in queries:
        ranked = [h.chunk.id for h in pipeline.search(q.query, k)]
        scores = score_query(ranked, q.relevant)
        for m in METRICS:
            totals[m] += scores[m]
        per_query.append({"id": q.id, "query": q.query, "relevant": q.relevant, "ranked": ranked, **scores})
    elapsed = (time.perf_counter() - start) * 1000 / max(len(queries), 1)
    n = max(len(queries), 1)
    return RunResult(pipeline.spec, {m: totals[m] / n for m in METRICS}, per_query, elapsed)

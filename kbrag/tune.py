"""Fit the lexical reranker's weights on the dev split with a small grid search."""

from __future__ import annotations

import itertools
import json

from .corpus import Chunk
from .evals import Query, ndcg_at
from .pipeline import build
from .rerank import WEIGHTS_FILE, LexicalReranker, idf_table

GRID = (0.0, 0.25, 0.5, 1.0, 2.0)


def tune(chunks: list[Chunk], queries: list[Query], first_stage: str = "hybrid:hashing", candidates: int = 20):
    retriever = build(first_stage, chunks).retriever
    reranker = LexicalReranker(idf_table(chunks), weights={"coverage": 1.0})
    # Features do not depend on the weights, so compute them once per (query, candidate).
    cached = []
    for q in queries:
        hits = retriever.search(q.query, candidates)
        feats = [reranker.features(q.query, h.chunk, r) for r, h in enumerate(hits, start=1)]
        cached.append((q, [h.chunk.id for h in hits], feats))

    best, best_score = None, -1.0
    for heading, phrase, prior in itertools.product(GRID, repeat=3):
        w = {"coverage": 1.0, "heading": heading, "phrase": phrase, "prior": prior}
        total = 0.0
        for q, ids, feats in cached:
            order = sorted(range(len(ids)), key=lambda i: -sum(w[k] * feats[i][k] for k in w))
            total += ndcg_at([ids[i] for i in order], q.relevant)
        if total > best_score + 1e-9:
            best, best_score = w, total
    return best, best_score / max(len(queries), 1)


def save(weights: dict[str, float]) -> None:
    WEIGHTS_FILE.write_text(json.dumps(weights, indent=2) + "\n")

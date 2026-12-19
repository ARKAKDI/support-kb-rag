"""First-stage retrievers: BM25, dense (any embedder) and a hybrid of both."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import numpy as np

from .bm25 import BM25
from .corpus import Chunk
from .embeddings import Embedder


@dataclass
class Hit:
    chunk: Chunk
    score: float


class Retriever(Protocol):
    name: str

    def search(self, query: str, k: int = 10) -> list[Hit]: ...


def _top(chunks: list[Chunk], scores, k: int) -> list[Hit]:
    order = sorted(range(len(chunks)), key=lambda i: (-scores[i], chunks[i].id))
    return [Hit(chunks[i], float(scores[i])) for i in order[:k]]


class BM25Retriever:
    name = "bm25"

    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.index = BM25([c.text for c in chunks])

    def search(self, query: str, k: int = 10) -> list[Hit]:
        return _top(self.chunks, self.index.scores(query), k)


class DenseRetriever:
    """Cosine similarity between the query vector and every chunk vector."""

    def __init__(self, chunks: list[Chunk], embedder: Embedder):
        self.name = f"dense:{embedder.name}"
        self.chunks, self.embedder = chunks, embedder
        texts = [c.text for c in chunks]
        embedder.fit(texts)
        self.matrix = embedder.embed(texts)

    def search(self, query: str, k: int = 10) -> list[Hit]:
        q = self.embedder.embed([query])[0]
        return _top(self.chunks, self.matrix @ q, k)


class HybridRetriever:
    """Reciprocal rank fusion: score = sum(1 / (rrf_k + rank)) over the retrievers.

    RRF ignores the raw scores, so BM25 scores and cosine similarities never have
    to be put on the same scale.
    """

    def __init__(self, retrievers: list[Retriever], rrf_k: int = 60, depth: int = 50):
        self.name = "hybrid:" + "+".join(r.name for r in retrievers)
        self.retrievers, self.rrf_k, self.depth = retrievers, rrf_k, depth

    def search(self, query: str, k: int = 10) -> list[Hit]:
        fused: dict[str, float] = {}
        chunks: dict[str, Chunk] = {}
        for retriever in self.retrievers:
            for rank, hit in enumerate(retriever.search(query, self.depth), start=1):
                fused[hit.chunk.id] = fused.get(hit.chunk.id, 0.0) + 1.0 / (self.rrf_k + rank)
                chunks[hit.chunk.id] = hit.chunk
        order = sorted(fused, key=lambda cid: (-fused[cid], cid))[:k]
        return [Hit(chunks[cid], fused[cid]) for cid in order]


def cosine(a: np.ndarray, b: np.ndarray) -> float:
    return float(a @ b / ((np.linalg.norm(a) * np.linalg.norm(b)) or 1.0))

"""Build a search pipeline from a short spec string.

    bm25                    BM25 only
    dense:lsa               dense retrieval with the LSA embedder
    hybrid:lsa              BM25 + dense:lsa fused with RRF
    hybrid:lsa>lexical      the same, then the top 20 reranked by the lexical reranker
    bm25>llm:openai/gpt-4o-mini
"""

from __future__ import annotations

from dataclasses import dataclass

from .corpus import Chunk
from .embeddings import make_embedder
from .rerank import Reranker, idf_table, make_reranker
from .retrieval import BM25Retriever, DenseRetriever, Hit, HybridRetriever, Retriever


@dataclass
class Pipeline:
    spec: str
    retriever: Retriever
    reranker: Reranker | None = None
    candidates: int = 20

    def search(self, query: str, k: int = 10) -> list[Hit]:
        if self.reranker is None:
            return self.retriever.search(query, k)
        hits = self.retriever.search(query, max(k, self.candidates))
        return self.reranker.rerank(query, hits)[:k]


def build(spec: str, chunks: list[Chunk], candidates: int = 20) -> Pipeline:
    first, _, second = spec.partition(">")
    kind, _, arg = first.partition(":")
    if kind == "bm25":
        retriever: Retriever = BM25Retriever(chunks)
    elif kind == "dense":
        retriever = DenseRetriever(chunks, make_embedder(arg or "lsa"))
    elif kind == "hybrid":
        retriever = HybridRetriever(
            [BM25Retriever(chunks), DenseRetriever(chunks, make_embedder(arg or "lsa"))]
        )
    else:
        raise ValueError(f"unknown retriever in {spec!r}")
    reranker = make_reranker(second, idf_table(chunks)) if second else None
    return Pipeline(spec, retriever, reranker, candidates)

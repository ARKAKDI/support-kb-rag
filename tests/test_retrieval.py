import numpy as np
import pytest

from kbrag.embeddings import HashingEmbedder, LSAEmbedder, make_embedder
from kbrag.pipeline import build
from kbrag.retrieval import BM25Retriever, Hit, HybridRetriever


def test_bm25_finds_keyword_section(chunks):
    hits = BM25Retriever(chunks).search("dispute fee chargeback", 3)
    assert hits[0].chunk.article == "disputes"


def test_hashing_vectors_are_unit_length_and_typo_tolerant():
    e = HashingEmbedder()
    v = e.embed(["refund timing", "refnd timing", "webhook signature"])
    assert np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=1e-5)
    assert v[0] @ v[1] > v[0] @ v[2]


def test_lsa_needs_fit_and_returns_fixed_dims(chunks):
    e = LSAEmbedder(dims=16)
    with pytest.raises(RuntimeError):
        e.embed(["x"])
    e.fit([c.text for c in chunks])
    assert e.embed(["refund", "payout"]).shape == (2, 16)


def test_unknown_embedder_and_pipeline():
    with pytest.raises(ValueError):
        make_embedder("word2vec")
    with pytest.raises(ValueError):
        build("tfidf", [])


class Fixed:
    def __init__(self, name, ids, chunks):
        self.name, self.ids, self.by_id = name, ids, {c.id: c for c in chunks}

    def search(self, query, k=10):
        return [Hit(self.by_id[i], 1.0) for i in self.ids[:k]]


def test_rrf_rewards_documents_ranked_well_by_both(chunks):
    a, b, c = chunks[0].id, chunks[1].id, chunks[2].id
    hybrid = HybridRetriever([Fixed("x", [a, b, c], chunks), Fixed("y", [b, c, a], chunks)], rrf_k=60)
    ranked = [h.chunk.id for h in hybrid.search("q", 3)]
    assert ranked[0] == b  # ranks 2 and 1 beat ranks 1 and 3
    assert hybrid.search("q", 1)[0].score == pytest.approx(1 / 62 + 1 / 61)


def test_pipeline_spec_builds_reranker(chunks):
    p = build("hybrid:hashing>lexical", chunks)
    assert p.reranker is not None and p.reranker.name == "lexical"
    assert len(p.search("refund to closed card", 5)) == 5

from kbrag.rerank import LexicalReranker, LLMReranker, idf_table, parse_ranking
from kbrag.retrieval import Hit


def test_parse_ranking_fills_missing_and_ignores_junk():
    assert parse_ranking("Sure! [3, 1]", 4) == [3, 1, 2, 4]
    assert parse_ranking("[9, 2, 2]", 3) == [2, 1, 3]
    assert parse_ranking("no idea", 3) is None


def test_llm_reranker_uses_model_order(chunks):
    hits = [Hit(c, 0.0) for c in chunks[:3]]
    r = LLMReranker("fake", chat=lambda model, prompt: "[2, 3, 1]")
    assert [h.chunk.id for h in r.rerank("q", hits)] == [chunks[1].id, chunks[2].id, chunks[0].id]


def test_llm_reranker_keeps_order_when_model_fails(chunks):
    hits = [Hit(c, 0.0) for c in chunks[:3]]

    def broken(model, prompt):
        raise TimeoutError

    r = LLMReranker("fake", chat=broken)
    assert r.rerank("q", hits) == hits
    assert r.fallbacks == 1


def test_lexical_reranker_prefers_phrase_and_heading_match(chunks):
    by_id = {c.id: c for c in chunks}
    target = by_id["idempotency#conflict-errors"]
    other = by_id["rate-limits#server-errors"]
    r = LexicalReranker(idf_table(chunks), weights={"coverage": 1, "heading": 1, "phrase": 2, "prior": 0.25})
    ranked = r.rerank("idempotency conflict error", [Hit(other, 1.0), Hit(target, 0.5)])
    assert ranked[0].chunk.id == target.id

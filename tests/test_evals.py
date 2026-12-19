import json

import pytest

from kbrag.cli import main
from kbrag.evals import ndcg_at, recall_at, reciprocal_rank, score_query


def test_metrics_by_hand():
    ranked, relevant = ["a", "b", "c", "d"], ["b", "d"]
    assert recall_at(ranked, relevant, 1) == 0
    assert recall_at(ranked, relevant, 3) == 0.5
    assert reciprocal_rank(ranked, relevant) == 0.5
    ideal = 1 + 1 / 1.584962500721156
    assert ndcg_at(ranked, relevant) == pytest.approx((1 / 1.584962500721156 + 1 / 2.321928094887362) / ideal)
    assert score_query(["b"], ["b"])["hit@1"] == 1.0


def test_queries_point_at_existing_sections(root, chunks):
    ids = {c.id for c in chunks}
    rows = [json.loads(l) for l in (root / "evals/queries.jsonl").read_text().splitlines()]
    assert {r["split"] for r in rows} == {"dev", "test"}
    for r in rows:
        assert set(r["relevant"]) <= ids, r["id"]


def test_eval_cli_writes_report_and_gates(root, tmp_path, monkeypatch):
    monkeypatch.chdir(root)
    out = tmp_path / "r"
    assert main(["eval", "--pipelines", "bm25", "--out", str(out), "--min-recall5", "0.5"]) == 0
    assert json.loads((out / "summary.json").read_text())["bm25"]["recall@5"] > 0.5
    assert main(["eval", "--pipelines", "bm25", "--out", str(out), "--min-recall5", "1.01"]) == 1


def test_tune_returns_weights_from_dev(root, chunks):
    from kbrag.evals import load_queries
    from kbrag.tune import tune

    weights, ndcg = tune(chunks, load_queries(root / "evals/queries.jsonl", "dev"))
    assert set(weights) == {"coverage", "heading", "phrase", "prior"}
    assert 0 < ndcg <= 1

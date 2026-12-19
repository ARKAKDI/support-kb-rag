"""Command line: search, eval, tune, ask."""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from .corpus import load_kb
from .evals import evaluate, load_queries
from .pipeline import build
from .report import table, write

DEFAULT_PIPELINES = "bm25,dense:hashing,dense:lsa,hybrid:lsa,hybrid:hashing,hybrid:hashing>lexical"

ANSWER_PROMPT = """You are a support agent for Paylane, a payment platform.
Answer the merchant's question using only the help-center sections below.
Cite the section id in square brackets after each fact, e.g. [refunds#how-long-refunds-take].
If the sections do not answer the question, say so and suggest contacting support.

{context}

Question: {question}"""


def cmd_search(args) -> int:
    pipeline = build(args.pipeline, load_kb(args.kb))
    for i, hit in enumerate(pipeline.search(args.query, args.k), start=1):
        print(f"{i:>2}. {hit.score:7.3f}  {hit.chunk.id}")
    return 0


def cmd_eval(args) -> int:
    chunks = load_kb(args.kb)
    queries = load_queries(args.queries, args.split)
    results = []
    for spec in [s.strip() for s in args.pipelines.split(",") if s.strip()]:
        results.append(evaluate(build(spec, chunks, args.candidates), queries))
    path = write(results, args.out, args.split, len(queries))
    print(table(results))
    print(f"\nreport: {path}")
    if args.min_recall5 is not None:
        gate = next((r for r in results if r.spec == (args.gate or results[-1].spec)), results[-1])
        value = gate.metrics["recall@5"]
        if value < args.min_recall5:
            print(f"FAIL: {gate.spec} recall@5 {value:.3f} < {args.min_recall5}", file=sys.stderr)
            return 1
        print(f"gate passed: {gate.spec} recall@5 {value:.3f} >= {args.min_recall5}")
    return 0


def cmd_tune(args) -> int:
    from .tune import save, tune

    weights, ndcg = tune(load_kb(args.kb), load_queries(args.queries, "dev"), args.first_stage)
    print(f"best weights on dev: {weights}  (ndcg@10 {ndcg:.3f})")
    if args.save:
        save(weights)
        print("saved to kbrag/rerank_weights.json")
    return 0


def cmd_ask(args) -> int:
    pipeline = build(args.pipeline, load_kb(args.kb))
    hits = pipeline.search(args.question, args.k)
    context = "\n\n".join(f"[{h.chunk.id}] {h.chunk.title} / {h.chunk.heading}\n{h.chunk.body}" for h in hits)
    prompt = ANSWER_PROMPT.format(context=context, question=args.question)
    if args.model and os.environ.get("OPENROUTER_API_KEY"):
        from .rerank import openrouter_chat

        print(openrouter_chat(args.model, prompt))
    else:
        print("No --model or OPENROUTER_API_KEY: showing the retrieved context the model would get.\n")
        print(context)
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="kbrag", description=__doc__)
    p.add_argument("--kb", default="kb", type=Path)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="show the ranked sections for one query")
    s.add_argument("query")
    s.add_argument("--pipeline", default="hybrid:hashing>lexical")
    s.add_argument("-k", type=int, default=5)
    s.set_defaults(func=cmd_search)

    e = sub.add_parser("eval", help="score pipelines on the labelled queries")
    e.add_argument("--pipelines", default=DEFAULT_PIPELINES)
    e.add_argument("--queries", default="evals/queries.jsonl", type=Path)
    e.add_argument("--split", default="test", choices=["dev", "test", "all"])
    e.add_argument("--candidates", type=int, default=20, help="first-stage depth before reranking")
    e.add_argument("--out", default="reports/latest", type=Path)
    e.add_argument("--min-recall5", type=float, help="exit 1 if the gated pipeline scores lower")
    e.add_argument("--gate", help="pipeline to gate on (default: the last one)")
    e.set_defaults(func=cmd_eval)

    t = sub.add_parser("tune", help="fit the lexical reranker weights on the dev split")
    t.add_argument("--queries", default="evals/queries.jsonl", type=Path)
    t.add_argument("--first-stage", default="hybrid:hashing")
    t.add_argument("--save", action="store_true")
    t.set_defaults(func=cmd_tune)

    a = sub.add_parser("ask", help="retrieve sections and answer with an LLM (optional)")
    a.add_argument("question")
    a.add_argument("--pipeline", default="hybrid:hashing>lexical")
    a.add_argument("--model", default=os.environ.get("ANSWER_MODEL", ""))
    a.add_argument("-k", type=int, default=4)
    a.set_defaults(func=cmd_ask)

    args = p.parse_args(argv)
    return args.func(args)

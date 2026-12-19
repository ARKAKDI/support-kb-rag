"""Second stage: re-order the first-stage candidates with a more expensive scorer."""

from __future__ import annotations

import json
import math
import os
import re
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

from .corpus import Chunk
from .retrieval import Hit
from .text import bigrams, tokenize

WEIGHTS_FILE = Path(__file__).with_name("rerank_weights.json")


class Reranker(Protocol):
    name: str

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]: ...


@dataclass
class LexicalReranker:
    """Offline reranker that looks at the query and one candidate together.

    Features per (query, chunk) pair:
      coverage  share of the query's IDF weight found in the chunk
      heading   share of the query's IDF weight found in the title and heading
      phrase    share of the query's word pairs that appear as pairs in the chunk
      prior     1 / rank from the first stage

    The weights are a linear model fitted on the dev queries only
    (`python -m kbrag tune`), so the test split stays untouched.
    """

    idf: dict[str, float]
    weights: dict[str, float] = field(default_factory=dict)
    name: str = "lexical"

    def __post_init__(self) -> None:
        if not self.weights:
            self.weights = (
                json.loads(WEIGHTS_FILE.read_text())
                if WEIGHTS_FILE.exists()
                else {"coverage": 1.0, "heading": 0.5, "phrase": 0.5, "prior": 0.5}
            )

    def features(self, query: str, chunk: Chunk, rank: int) -> dict[str, float]:
        q = tokenize(query)
        if not q:
            return {"coverage": 0.0, "heading": 0.0, "phrase": 0.0, "prior": 1.0 / rank}
        body = tokenize(chunk.text)
        body_set, head_set = set(body), set(tokenize(f"{chunk.title} {chunk.heading}"))
        weight = {t: self.idf.get(t, max(self.idf.values(), default=1.0)) for t in set(q)}
        total = sum(weight.values()) or 1.0
        qb = bigrams(q)
        return {
            "coverage": sum(w for t, w in weight.items() if t in body_set) / total,
            "heading": sum(w for t, w in weight.items() if t in head_set) / total,
            "phrase": len(qb & bigrams(body)) / len(qb) if qb else 0.0,
            "prior": 1.0 / rank,
        }

    def score(self, feats: dict[str, float]) -> float:
        return sum(self.weights.get(name, 0.0) * value for name, value in feats.items())

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        scored = [
            Hit(h.chunk, self.score(self.features(query, h.chunk, rank)))
            for rank, h in enumerate(hits, start=1)
        ]
        return sorted(scored, key=lambda h: -h.score)


class CrossEncoderReranker:
    """A sentence-transformers cross-encoder, e.g. cross-encoder/ms-marco-MiniLM-L-6-v2."""

    def __init__(self, model: str):
        from sentence_transformers import CrossEncoder  # optional dependency

        self.name = f"ce:{model}"
        self.model = CrossEncoder(model)

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        scores = self.model.predict([(query, h.chunk.text) for h in hits])
        return [Hit(h.chunk, float(s)) for h, s in sorted(zip(hits, scores), key=lambda x: -x[1])]


LLM_PROMPT = """You rank help-center sections for a support agent.
Question: {query}

Sections:
{sections}

Return only a JSON array with the section numbers, most useful first, e.g. [3, 1, 2]."""


def openrouter_chat(model: str, prompt: str, timeout: int = 60) -> str:
    req = urllib.request.Request(
        "https://openrouter.ai/api/v1/chat/completions",
        data=json.dumps(
            {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": 0}
        ).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ['OPENROUTER_API_KEY']}",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)["choices"][0]["message"]["content"]


class LLMReranker:
    """Listwise reranking with an LLM through OpenRouter.

    If the call fails or the answer is not a valid ranking, the first-stage order is
    kept, so a bad model response can never drop a candidate.
    """

    def __init__(self, model: str, chat: Callable[[str, str], str] = openrouter_chat, top_n: int = 10):
        self.name = f"llm:{model}"
        self.model, self.chat, self.top_n = model, chat, top_n
        self.fallbacks = 0

    def rerank(self, query: str, hits: list[Hit]) -> list[Hit]:
        head, tail = hits[: self.top_n], hits[self.top_n :]
        sections = "\n".join(
            f"[{i}] {h.chunk.title} / {h.chunk.heading}: {h.chunk.body[:400]}"
            for i, h in enumerate(head, start=1)
        )
        try:
            raw = self.chat(self.model, LLM_PROMPT.format(query=query, sections=sections))
            order = parse_ranking(raw, len(head))
        except Exception:
            order = None
        if order is None:
            self.fallbacks += 1
            return hits
        return [head[i - 1] for i in order] + tail


def parse_ranking(raw: str, n: int) -> list[int] | None:
    """Accept '[3, 1, 2]' anywhere in the text; add any numbers the model left out."""
    match = re.search(r"\[[\d,\s]*\]", raw)
    if not match:
        return None
    seen: list[int] = []
    for x in json.loads(match.group(0)):
        if isinstance(x, int) and 1 <= x <= n and x not in seen:
            seen.append(x)
    if not seen:
        return None
    return seen + [i for i in range(1, n + 1) if i not in seen]


def make_reranker(spec: str, idf: dict[str, float]) -> Reranker:
    if spec == "lexical":
        return LexicalReranker(idf)
    if spec.startswith("ce:"):
        return CrossEncoderReranker(spec[3:])
    if spec.startswith("llm:"):
        return LLMReranker(spec[4:])
    raise ValueError(f"unknown reranker {spec!r} (use lexical, ce:<model> or llm:<model>)")


def idf_table(chunks: list[Chunk]) -> dict[str, float]:
    n = len(chunks)
    df: dict[str, int] = {}
    for chunk in chunks:
        for term in set(tokenize(chunk.text)):
            df[term] = df.get(term, 0) + 1
    return {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}

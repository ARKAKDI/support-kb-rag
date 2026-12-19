"""Embedders turn text into unit-length vectors. Two run offline with numpy only;
two use real embedding models when you have them."""

from __future__ import annotations

import hashlib
import json
import math
import os
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Protocol

import numpy as np

from .text import tokenize


class Embedder(Protocol):
    name: str

    def fit(self, texts: list[str]) -> None: ...
    def embed(self, texts: list[str]) -> np.ndarray: ...


def _normalize(m: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(m, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return m / norms


class HashingEmbedder:
    """Signed feature hashing of words and character n-grams.

    No training and no model download. Character n-grams make it tolerant to typos
    and word forms ("refnd", "refunded"), but it still only matches surface text.
    """

    name = "hashing"

    def __init__(self, dim: int = 1024, ngram: tuple[int, int] = (3, 5)):
        self.dim, self.ngram = dim, ngram

    def fit(self, texts: list[str]) -> None:  # stateless
        pass

    def _features(self, text: str) -> Counter[str]:
        feats: Counter[str] = Counter()
        for tok in tokenize(text):
            feats["w:" + tok] += 2
            padded = f"<{tok}>"
            for n in range(self.ngram[0], self.ngram[1] + 1):
                for i in range(len(padded) - n + 1):
                    feats["c:" + padded[i : i + n]] += 1
        return feats

    def embed(self, texts: list[str]) -> np.ndarray:
        out = np.zeros((len(texts), self.dim), dtype=np.float32)
        for row, text in enumerate(texts):
            for feat, count in self._features(text).items():
                h = int.from_bytes(hashlib.blake2b(feat.encode(), digest_size=8).digest(), "little")
                sign = 1.0 if h & 1 else -1.0
                out[row, (h >> 1) % self.dim] += sign * (1 + math.log(count))
        return _normalize(out)


class LSAEmbedder:
    """Latent semantic analysis: TF-IDF fitted on the knowledge base, reduced with SVD.

    Terms that appear in the same sections end up close together, so a query can
    match a section that uses different words. It is learned from this corpus only,
    so it knows nothing outside it.
    """

    name = "lsa"

    def __init__(self, dims: int = 48):
        self.dims = dims
        self.vocab: dict[str, int] = {}

    def _counts(self, text: str) -> Counter[str]:
        toks = tokenize(text)
        return Counter(toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])])

    def _tfidf(self, texts: list[str]) -> np.ndarray:
        m = np.zeros((len(texts), len(self.vocab)), dtype=np.float64)
        for row, text in enumerate(texts):
            for term, count in self._counts(text).items():
                col = self.vocab.get(term)
                if col is not None:
                    m[row, col] = (1 + math.log(count)) * self.idf[col]
        return m

    def fit(self, texts: list[str]) -> None:
        df: Counter[str] = Counter()
        for text in texts:
            df.update(self._counts(text).keys())
        self.vocab = {term: i for i, term in enumerate(sorted(df))}
        n = len(texts)
        self.idf = np.array([math.log((1 + n) / (1 + df[t])) + 1 for t in sorted(df)])
        m = _normalize(self._tfidf(texts))
        _, s, vt = np.linalg.svd(m, full_matrices=False)
        k = min(self.dims, len(s))
        self.components = vt[:k].T  # terms x k
        self.scale = 1.0 / s[:k]

    def embed(self, texts: list[str]) -> np.ndarray:
        if not self.vocab:
            raise RuntimeError("LSAEmbedder.fit() must be called first")
        m = _normalize(self._tfidf(texts))
        return _normalize((m @ self.components) * self.scale).astype(np.float32)


class SentenceTransformerEmbedder:
    """Any sentence-transformers model, e.g. all-MiniLM-L6-v2 or bge-small-en-v1.5.

    Needs `pip install sentence-transformers` and downloads the model on first use.
    """

    def __init__(self, model: str):
        from sentence_transformers import SentenceTransformer  # optional dependency

        self.name = f"st:{model}"
        self.model = SentenceTransformer(model)

    def fit(self, texts: list[str]) -> None:
        pass

    def embed(self, texts: list[str]) -> np.ndarray:
        vecs = self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
        return np.asarray(vecs, dtype=np.float32)


class APIEmbedder:
    """An OpenAI-compatible /embeddings endpoint (OpenAI, a local Ollama or vLLM server, ...).

    Set EMBEDDINGS_API_KEY and, for anything but OpenAI, EMBEDDINGS_BASE_URL.
    Vectors are cached on disk by text hash, so re-running evals costs nothing.
    """

    def __init__(self, model: str, cache_dir: str | Path = ".cache/embeddings", batch: int = 64):
        self.name = f"api:{model}"
        self.model, self.batch = model, batch
        self.base_url = os.environ.get("EMBEDDINGS_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.api_key = os.environ.get("EMBEDDINGS_API_KEY", "")
        self.cache_file = Path(cache_dir) / f"{model.replace('/', '_')}.json"
        self.cache: dict[str, list[float]] = (
            json.loads(self.cache_file.read_text()) if self.cache_file.exists() else {}
        )

    def fit(self, texts: list[str]) -> None:
        pass

    def _request(self, texts: list[str]) -> list[list[float]]:
        body = json.dumps({"model": self.model, "input": texts}).encode()
        req = urllib.request.Request(
            f"{self.base_url}/embeddings",
            data=body,
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.api_key}"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.load(resp)["data"]
        return [item["embedding"] for item in sorted(data, key=lambda d: d["index"])]

    def embed(self, texts: list[str]) -> np.ndarray:
        keys = [hashlib.sha256(t.encode()).hexdigest() for t in texts]
        missing = [(k, t) for k, t in zip(keys, texts) if k not in self.cache]
        for i in range(0, len(missing), self.batch):
            part = missing[i : i + self.batch]
            for (key, _), vec in zip(part, self._request([t for _, t in part])):
                self.cache[key] = vec
        if missing:
            self.cache_file.parent.mkdir(parents=True, exist_ok=True)
            self.cache_file.write_text(json.dumps(self.cache))
        return _normalize(np.array([self.cache[k] for k in keys], dtype=np.float32))


def make_embedder(spec: str) -> Embedder:
    if spec == "hashing":
        return HashingEmbedder()
    if spec == "lsa":
        return LSAEmbedder()
    if spec.startswith("st:"):
        return SentenceTransformerEmbedder(spec[3:])
    if spec.startswith("api:"):
        return APIEmbedder(spec[4:])
    raise ValueError(f"unknown embedder {spec!r} (use hashing, lsa, st:<model> or api:<model>)")

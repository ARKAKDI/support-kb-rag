"""Tokenisation shared by BM25, the embedders and the reranker."""

from __future__ import annotations

import re

STOPWORDS = frozenset(
    """a about after all also an and any are as at be been before but by can could do does
    did for from get got has have how i if in into is it its just let me my no not of on or
    our out over same so some than that the their them then there these they this to up us
    was we were what when where which while who why will with would you your""".split()
)

_TOKEN = re.compile(r"[a-z0-9_€]+")
_SUFFIXES = ("ations", "ation", "ings", "ing", "ies", "ied", "ed", "es", "s", "ly")


def stem(word: str) -> str:
    """A deliberately small suffix stripper: 'refunds' and 'refunded' -> 'refund'."""
    if len(word) <= 3 or not word.isalpha():
        return word
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            if suffix in ("ies", "ied"):
                word += "y"
            break
    return word


def tokenize(text: str) -> list[str]:
    """Lowercase, split, drop stopwords, stem. Codes like do_not_honor are kept whole and split."""
    out: list[str] = []
    for raw in _TOKEN.findall(text.lower()):
        if raw in STOPWORDS:
            continue
        out.append(stem(raw))
        if "_" in raw:
            out.extend(stem(p) for p in raw.split("_") if p and p not in STOPWORDS)
    return out


def bigrams(tokens: list[str]) -> set[tuple[str, str]]:
    return set(zip(tokens, tokens[1:]))

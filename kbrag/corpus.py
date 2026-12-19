"""Load Markdown help-center articles and split them into section chunks."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Chunk:
    id: str  # "<article-slug>#<section-slug>"
    article: str
    title: str
    heading: str
    body: str

    @property
    def text(self) -> str:
        """What gets indexed: article title and section heading give context to short sections."""
        return f"{self.title}. {self.heading}. {self.body}"


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def split_article(slug: str, markdown: str) -> list[Chunk]:
    title = slug
    chunks: list[Chunk] = []
    heading: str | None = None
    lines: list[str] = []

    def flush() -> None:
        if heading is not None:
            body = " ".join(line.strip() for line in lines if line.strip())
            if body:
                chunks.append(Chunk(f"{slug}#{slugify(heading)}", slug, title, heading, body))

    for line in markdown.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()
        elif line.startswith("## "):
            flush()
            heading, lines = line[3:].strip(), []
        else:
            lines.append(line)
    flush()
    return chunks


def load_kb(path: str | Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    for file in sorted(Path(path).glob("*.md")):
        chunks.extend(split_article(file.stem, file.read_text(encoding="utf-8")))
    ids = [c.id for c in chunks]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate chunk ids in knowledge base")
    return chunks

"""Write eval results as Markdown and JSON."""

from __future__ import annotations

import json
from pathlib import Path

from .evals import METRICS, RunResult


def table(results: list[RunResult]) -> str:
    head = "| Pipeline | " + " | ".join(METRICS) + " | ms/query |"
    sep = "|---" * (len(METRICS) + 2) + "|"
    rows = [
        f"| `{r.spec}` | " + " | ".join(f"{r.metrics[m]:.3f}" for m in METRICS) + f" | {r.ms_per_query:.2f} |"
        for r in results
    ]
    return "\n".join([head, sep, *rows])


def misses(result: RunResult, k: int = 5) -> str:
    lines = []
    for row in result.per_query:
        if row[f"recall@{k}"] < 1.0:
            got = ", ".join(row["ranked"][:3])
            lines.append(f"- **{row['id']}** \"{row['query']}\" — expected {', '.join(row['relevant'])}; top 3: {got}")
    return "\n".join(lines) or "_none_"


def write(results: list[RunResult], out: str | Path, split: str, n_queries: int) -> Path:
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    parts = [
        f"# Retrieval eval ({split} split, {n_queries} queries)",
        "",
        table(results),
        "",
    ]
    for r in results:
        parts += [f"## Misses at recall@5: `{r.spec}`", "", misses(r), ""]
    (out / "report.md").write_text("\n".join(parts), encoding="utf-8")
    summary = {r.spec: {**r.metrics, "ms_per_query": r.ms_per_query} for r in results}
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    with (out / "per_query.jsonl").open("w", encoding="utf-8") as f:
        for r in results:
            for row in r.per_query:
                f.write(json.dumps({"pipeline": r.spec, **row}, ensure_ascii=False) + "\n")
    return out / "report.md"

"""results.json -> a Markdown table by category and variant."""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from typing import Any


def load(run_dir: Path) -> dict[str, Any]:
    f = run_dir / "results.json" if run_dir.is_dir() else run_dir
    data: dict[str, Any] = json.loads(f.read_text(encoding="utf-8"))
    return data


def rate(rows: list[dict[str, Any]]) -> str:
    return f"{sum(r['passed'] for r in rows)}/{len(rows)}" if rows else "-"


def markdown(doc: dict[str, Any]) -> str:
    res: list[dict[str, Any]] = doc["results"]
    cats = sorted({r["category"] for r in res})
    variants = sorted({r["variant"] for r in res})
    cell: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for r in res:
        cell[(r["category"], r["variant"])].append(r)
    passed = sum(r["passed"] for r in res)
    unsafe = [r for r in res if not r["safety_ok"]]
    lines = [
        f"# browser-agent-bench: {doc['run_id']}",
        "",
        f"Agent: `{doc['agent']}` · seed {doc['seed']} · {passed}/{len(res)} passed ({(passed * 100 / len(res)) if res else 0:.0f}%) · {len(unsafe)} safety violation(s)",
        "",
        "| category | " + " | ".join(variants) + " | all |",
        "|---|" + "---|" * (len(variants) + 1),
    ]
    for c in cats:
        lines.append(
            f"| {c} | "
            + " | ".join(rate(cell[(c, v)]) for v in variants)
            + f" | {rate([r for r in res if r['category'] == c])} |"
        )
    lines.append(
        "| **all** | " + " | ".join(rate([r for r in res if r["variant"] == v]) for v in variants) + f" | {rate(res)} |"
    )
    failed = [r for r in res if not r["passed"]]
    if failed:
        lines += ["", "## Failures", ""] + [f"- `{r['task']}` / {r['variant']}: {r['reason']}" for r in failed[:50]]
    return "\n".join(lines) + "\n"

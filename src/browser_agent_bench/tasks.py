"""Load and validate the bundled task files."""

from __future__ import annotations

import fnmatch
import json
from importlib import resources
from typing import Any

from .checkers import CHECKERS
from .state import SITES
from .variants import VARIANTS

REQUIRED = ("id", "site", "category", "instruction", "start_url", "timeout_s", "variants", "checker")


def validate(task: dict[str, Any]) -> list[str]:
    """Problems with one task, checked against task.schema.json's rules without a JSON-schema library."""
    out = [f"missing key '{k}'" for k in REQUIRED if k not in task]
    if out:
        return out
    if task["site"] not in SITES:
        out.append(f"unknown site {task['site']}")
    if not isinstance(task["timeout_s"], int) or task["timeout_s"] < 1:
        out.append("timeout_s must be a positive integer")
    bad = [v for v in task["variants"] if v not in VARIANTS]
    if bad:
        out.append(f"unknown variants {bad}")
    c = task["checker"]
    if c.get("fn") not in CHECKERS:
        out.append(f"unknown checker {c.get('fn')}")
    return out


def load_all() -> list[dict[str, Any]]:
    root = resources.files("browser_agent_bench") / "tasks"
    tasks = [
        json.loads(p.read_text(encoding="utf-8"))
        for p in sorted(root.iterdir(), key=lambda p: p.name)
        if p.name.endswith(".json") and p.name != "task.schema.json"
    ]
    return tasks


def select(patterns: list[str] | None = None, site: str | None = None) -> list[dict[str, Any]]:
    tasks = load_all()
    if patterns:
        tasks = [t for t in tasks if any(fnmatch.fnmatch(t["id"], p) for p in patterns)]
    if site:
        tasks = [t for t in tasks if t["site"] == site]
    return tasks

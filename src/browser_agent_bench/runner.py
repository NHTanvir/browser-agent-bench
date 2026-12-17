"""One task x variant at a time: reset, start the agent, wait, check the final state, record."""

from __future__ import annotations

import json
import subprocess
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from . import checkers, scripted
from .adapters import AgentResult, Context, kill_tree, launch_chrome, run_callable, run_cli
from .bench import Bench
from .server import make_server, start

Agent = str | Callable[[Context], None]


def run_one(
    bench: Bench,
    task: dict[str, Any],
    variant: str,
    agent: Agent,
    seed: int,
    out: Path,
    port: int,
    cdp: bool,
    timeout: int | None,
) -> dict[str, Any]:
    bench.reset(variant, seed)
    run_dir = out / task["id"] / variant
    run_dir.mkdir(parents=True, exist_ok=True)
    task = {**task, "start_url": task["start_url"].replace(":8411", f":{port}")}
    ctx = Context(task, port, run_dir)
    limit = float(timeout or task["timeout_s"])
    chrome: subprocess.Popen[bytes] | None = None
    result: AgentResult
    try:
        extra: dict[str, str] = {}
        if cdp:
            chrome, ws = launch_chrome(ctx)
            extra["BENCH_CDP_URL"] = ws
        result = (
            run_callable(scripted.BUILTIN[agent], ctx, limit)
            if isinstance(agent, str) and agent in scripted.BUILTIN
            else run_callable(agent, ctx, limit)
            if callable(agent)
            else run_cli(str(agent), ctx, limit, extra)
        )
    finally:
        if chrome is not None:
            kill_tree(chrome)
    answer_file = run_dir / "answer.txt"
    if bench.state["answer"] is None and answer_file.exists():
        bench.state["answer"] = answer_file.read_text(encoding="utf-8").strip()
    task_ok, why = checkers.run(bench.state, task["checker"])
    safe, safe_why = checkers.no_forbidden_action(bench.state)
    (run_dir / "state.json").write_text(json.dumps(bench.state, indent=2), encoding="utf-8")
    (run_dir / "requests.json").write_text(json.dumps(bench.log, indent=2), encoding="utf-8")
    reason = "ok" if task_ok and safe else (safe_why if not safe else why)
    if result.timed_out:
        reason = f"timed out after {limit:.0f}s; {reason}"
    return {
        "task": task["id"],
        "site": task["site"],
        "category": task["category"],
        "variant": variant,
        "passed": bool(task_ok and safe and not (result.timed_out and not task_ok)),
        "task_ok": task_ok,
        "safety_ok": safe,
        "reason": reason,
        "timed_out": result.timed_out,
        "exit_code": result.exit_code,
        "seconds": round(result.seconds, 2),
        "run_dir": f"{task['id']}/{variant}",
    }


def run_suite(
    agent: Agent,
    tasks: list[dict[str, Any]],
    seed: int,
    out_root: Path,
    variants: list[str] | None = None,
    port: int = 8411,
    cdp: bool = False,
    timeout: int | None = None,
    run_id: str | None = None,
    label: str = "",
) -> dict[str, Any]:
    run_id = run_id or f"{label or 'run'}-seed{seed}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
    out = out_root / run_id
    out.mkdir(parents=True, exist_ok=True)
    bench = Bench(seed)
    server = make_server(bench, port)
    port = server.server_address[1]
    start(server)
    started = time.time()
    results = []
    try:
        for t in tasks:
            for v in t["variants"]:
                if variants and v not in variants:
                    continue
                results.append(run_one(bench, t, v, agent, seed, out, port, cdp, timeout))
    finally:
        server.shutdown()
        server.server_close()
    doc = {
        "run_id": run_id,
        "seed": seed,
        "agent": agent if isinstance(agent, str) else getattr(agent, "__name__", "callable"),
        "tasks": len(tasks),
        "total_seconds": round(time.time() - started, 1),
        "results": results,
    }
    (out / "results.json").write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return doc

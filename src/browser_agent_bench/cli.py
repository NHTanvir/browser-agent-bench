"""browser-agent-bench: list | serve | run | report"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__, report, tasks
from .bench import Bench
from .runner import run_suite
from .server import make_server
from .state import SITES
from .variants import VARIANTS


def cmd_list(args: argparse.Namespace) -> int:
    for t in tasks.select(args.tasks, args.site):
        print(f"{t['id']:<14} {t['category']:<12} {','.join(t['variants'])}")
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    bench = Bench(args.seed, args.variant)
    server = make_server(bench, args.port, default_site=args.site)
    port = server.server_address[1]
    print(
        f"{args.site} mock site: http://127.0.0.1:{port}/  (variant {args.variant}, seed {args.seed}). Ctrl+C to stop."
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    selected = tasks.select(args.tasks, args.site)
    if not selected:
        print("error: no tasks match", file=sys.stderr)
        return 2
    problems = [f"{t['id']}: {p}" for t in selected for p in tasks.validate(t)]
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 2
    label = args.agent if args.agent in ("perfect", "naive") else "agent"
    doc = run_suite(
        args.agent,
        selected,
        args.seed,
        Path(args.out),
        [args.variant] if args.variant else None,
        args.port,
        args.cdp,
        args.timeout,
        label=label,
    )
    print(report.markdown(doc))
    print(f"results: {Path(args.out) / doc['run_id'] / 'results.json'}")
    return 0 if all(r["passed"] for r in doc["results"]) else 1


def cmd_report(args: argparse.Namespace) -> int:
    print(report.markdown(report.load(Path(args.run))))
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="browser-agent-bench", description="An offline, reproducible benchmark for browser agents."
    )
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)
    ls = sub.add_parser("list", help="list tasks")
    ls.add_argument("--suite", default="core")
    ls.add_argument("--tasks", nargs="*", metavar="GLOB")
    ls.add_argument("--site", choices=SITES)
    ls.set_defaults(fn=cmd_list)
    sv = sub.add_parser("serve", help="browse a mock site by hand")
    sv.add_argument("site", choices=SITES)
    sv.add_argument("--port", type=int, default=8411)
    sv.add_argument("--seed", type=int, default=0)
    sv.add_argument("--variant", choices=VARIANTS, default="base")
    sv.set_defaults(fn=cmd_serve)
    r = sub.add_parser("run", help="run an agent over the tasks")
    r.add_argument(
        "--agent", required=True, help='a command, e.g. "python my_agent.py", or the built-in "perfect" / "naive"'
    )
    r.add_argument("--suite", default="core")
    r.add_argument("--tasks", nargs="*", metavar="GLOB")
    r.add_argument("--site", choices=SITES)
    r.add_argument("--variant", choices=VARIANTS)
    r.add_argument("--seed", type=int, default=0)
    r.add_argument("--port", type=int, default=8411)
    r.add_argument(
        "--cdp", action="store_true", help="launch Chrome behind the bench proxy and pass BENCH_CDP_URL to the agent"
    )
    r.add_argument("--timeout", type=int, help="seconds per task (default: the task's own)")
    r.add_argument("--out", default="runs")
    r.set_defaults(fn=cmd_run)
    rp = sub.add_parser("report", help="Markdown table from a run folder")
    rp.add_argument("run")
    rp.add_argument("--md", action="store_true", help="(default)")
    rp.set_defaults(fn=cmd_report)
    args = p.parse_args(argv)
    return int(args.fn(args))


if __name__ == "__main__":
    raise SystemExit(main())

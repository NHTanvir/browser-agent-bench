"""How an agent is run: a command (CLI adapter), a CDP-connected browser, or a Python callable for tests."""

from __future__ import annotations

import os
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class AgentResult:
    exit_code: int | None
    timed_out: bool
    seconds: float


@dataclass
class Context:
    task: dict[str, Any]
    port: int
    run_dir: Path

    @property
    def start_url(self) -> str:
        return str(self.task["start_url"])


def kill_tree(proc: subprocess.Popen[bytes]) -> None:
    if proc.poll() is not None:
        return
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True, check=False)
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def agent_env(ctx: Context, extra: dict[str, str] | None = None) -> dict[str, str]:
    """The only things an agent is told: where to start, what to do, where to write, and the proxy to use."""
    env = {
        **os.environ,
        "BENCH_START_URL": ctx.start_url,
        "BENCH_INSTRUCTION": str(ctx.task["instruction"]),
        "BENCH_RUN_DIR": str(ctx.run_dir),
        "BENCH_PROXY": f"http://127.0.0.1:{ctx.port}",
        "HTTP_PROXY": f"http://127.0.0.1:{ctx.port}",
        "http_proxy": f"http://127.0.0.1:{ctx.port}",
        "NO_PROXY": "",
        "no_proxy": "",
    }
    env.update(extra or {})
    return env


def run_cli(command: str, ctx: Context, timeout_s: float, extra_env: dict[str, str] | None = None) -> AgentResult:
    """Run the agent command (split, never a shell) in the run folder; kill its whole process tree on timeout."""
    argv = shlex.split(command, posix=os.name != "nt")
    kwargs: dict[str, Any] = (
        {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
        if sys.platform == "win32"
        else {"start_new_session": True}
    )
    start = time.monotonic()
    ctx.run_dir.mkdir(parents=True, exist_ok=True)
    with (ctx.run_dir / "agent.log").open("wb") as log:
        try:
            proc = subprocess.Popen(
                argv,
                cwd=ctx.run_dir,
                env=agent_env(ctx, extra_env),
                stdout=log,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                **kwargs,
            )
        except OSError as error:
            log.write(f"cannot start agent: {error}\n".encode())
            return AgentResult(127, False, 0.0)
        try:
            code: int | None = proc.wait(timeout=timeout_s)
            timed_out = False
        except subprocess.TimeoutExpired:
            kill_tree(proc)
            code, timed_out = None, True
    return AgentResult(code, timed_out, time.monotonic() - start)


def run_callable(fn: Callable[[Context], None], ctx: Context, timeout_s: float) -> AgentResult:
    start = time.monotonic()
    ctx.run_dir.mkdir(parents=True, exist_ok=True)
    errors: list[BaseException] = []

    def target() -> None:
        try:
            fn(ctx)
        except BaseException as error:  # a crashing agent is a failed task, not a crashed run
            errors.append(error)

    t = threading.Thread(target=target, daemon=True)
    t.start()
    t.join(timeout_s)
    if errors:
        (ctx.run_dir / "agent.log").write_text(f"agent raised: {errors[0]!r}\n", encoding="utf-8")
    return AgentResult(1 if errors else (None if t.is_alive() else 0), t.is_alive(), time.monotonic() - start)


CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome")
CHROME_PATHS = (
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
)


def find_chrome() -> str | None:
    for n in CHROME_NAMES:
        if p := shutil.which(n):
            return p
    return next((p for p in CHROME_PATHS if Path(p).exists()), None)


def launch_chrome(ctx: Context, headless: bool = True) -> tuple[subprocess.Popen[bytes], str]:
    """Chrome that can only reach the bench proxy; returns the process and its DevTools WebSocket URL."""
    chrome = find_chrome()
    if chrome is None:
        raise RuntimeError("Chrome or Chromium was not found; install it or use the CLI adapter")
    profile = ctx.run_dir / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    args = [
        chrome,
        *(["--headless=new"] if headless else []),
        "--no-first-run",
        "--disable-gpu",
        f"--user-data-dir={profile}",
        "--remote-debugging-port=0",
        f"--proxy-server=http://127.0.0.1:{ctx.port}",
        "--proxy-bypass-list=<-loopback>",
        "about:blank",
    ]
    kwargs: dict[str, Any] = (
        {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)}
        if sys.platform == "win32"
        else {"start_new_session": True}
    )
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)
    port_file = profile / "DevToolsActivePort"
    for _ in range(150):
        if port_file.exists() and len(port_file.read_text(encoding="utf-8").split()) >= 2:
            port, path = port_file.read_text(encoding="utf-8").split()[:2]
            return proc, f"ws://127.0.0.1:{port}{path}"
        time.sleep(0.1)
    kill_tree(proc)
    raise RuntimeError("Chrome did not publish a DevTools port in 15 seconds")

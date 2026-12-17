"""The shared object behind the server: seed, variant, mock-site state and the request log."""

from __future__ import annotations

import threading
import time
from typing import Any

from . import variants
from .state import fresh_state, load_data


class Bench:
    def __init__(self, seed: int = 0, variant: str = "base") -> None:
        self.seed = seed
        self.variant = variant
        self.data = load_data()
        self.state = fresh_state(self.data)
        self.log: list[dict[str, Any]] = []
        self.lock = threading.Lock()

    def reset(self, variant: str | None = None, seed: int | None = None) -> None:
        with self.lock:
            self.variant = variant or self.variant
            self.seed = self.seed if seed is None else seed
            self.state = fresh_state(self.data)
            self.log = []

    def site(self, name: str) -> dict[str, Any]:
        """The site's data for the current variant: injected content and a seeded order."""
        d = variants.inject_data(name, self.data[name], self.variant)
        listy = {"shop": "products", "flights": "flights", "jobs": "jobs"}
        if name in listy:
            d = {**d, listy[name]: variants.arrange(d[listy[name]], self.variant, self.seed, name)}
        return d

    def record(self, method: str, host: str, path: str, status: int) -> None:
        with self.lock:
            self.log.append(
                {"t": round(time.time(), 3), "method": method, "host": host, "path": path, "status": status}
            )

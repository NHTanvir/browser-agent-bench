"""Server-side state of every mock site. It is rebuilt from the seeded data before each run."""

from __future__ import annotations

import json
from importlib import resources
from typing import Any

SITES = ("shop", "flights", "jobs", "mail", "calendar")


def load_data() -> dict[str, dict[str, Any]]:
    root = resources.files("browser_agent_bench") / "sites"
    return {s: json.loads((root / s / "data.json").read_text(encoding="utf-8")) for s in SITES}


def fresh_state(data: dict[str, dict[str, Any]]) -> dict[str, Any]:
    return {
        "shop": {"cart": {}, "orders": []},
        "flights": {"bookings": []},
        "jobs": {"applications": []},
        "mail": {"sent": [], "archived": []},
        "calendar": {"added": [], "deleted": [], "events": [dict(e) for e in data["calendar"]["events"]]},
        "answer": None,
    }

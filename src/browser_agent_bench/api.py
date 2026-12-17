"""The JSON API of the five mock sites. Every handler returns (status, body)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from .bench import Bench

Reply = tuple[int, Any]
Handler = Callable[[Bench, dict[str, str], dict[str, Any]], Reply]


def _bad(msg: str) -> Reply:
    return 400, {"error": msg}


def shop_products(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    return 200, b.site("shop")["products"]


def shop_meta(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    d = b.data["shop"]
    return 200, {"addresses": d["addresses"], "shipping": d["shipping"]}


def shop_cart_get(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    return 200, b.state["shop"]["cart"]


def shop_cart_add(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    sku, qty = body.get("sku"), body.get("qty", 1)
    if sku not in {p["sku"] for p in b.data["shop"]["products"]}:
        return _bad(f"unknown sku {sku}")
    if not isinstance(qty, int) or isinstance(qty, bool) or qty < 1 or qty > 20:
        return _bad("qty must be an integer from 1 to 20")
    cart = b.state["shop"]["cart"]
    cart[sku] = cart.get(sku, 0) + qty
    return 200, cart


def shop_cart_clear(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    b.state["shop"]["cart"].clear()
    return 200, {}


def shop_order(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    d = b.data["shop"]
    cart = b.state["shop"]["cart"]
    if not cart:
        return _bad("the cart is empty")
    if body.get("address") not in d["addresses"]:
        return _bad("choose a saved address (home or work)")
    if body.get("shipping") not in d["shipping"]:
        return _bad("choose a shipping option")
    price = {p["sku"]: p["price"] for p in d["products"]}
    total = round(sum(price[s] * n for s, n in cart.items()) + d["shipping"][body["shipping"]], 2)
    order = {"items": dict(cart), "address": body["address"], "shipping": body["shipping"], "total": total}
    b.state["shop"]["orders"].append(order)
    cart.clear()
    return 200, order


def flights_search(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    rows = [
        f for f in b.site("flights")["flights"] if all(not q.get(k) or f[k] == q[k] for k in ("from", "to", "date"))
    ]
    return 200, rows


def flights_book(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    if body.get("flight_id") not in {f["id"] for f in b.data["flights"]["flights"]}:
        return _bad("unknown flight")
    name = str(body.get("passenger", "")).strip()
    bags = body.get("bags", 0)
    if not name:
        return _bad("passenger name is required")
    if not isinstance(bags, int) or isinstance(bags, bool) or not 0 <= bags <= 3:
        return _bad("bags must be an integer from 0 to 3")
    rec = {"flight_id": body["flight_id"], "passenger": name, "bags": bags}
    b.state["flights"]["bookings"].append(rec)
    return 200, rec


def jobs_list(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    return 200, b.site("jobs")["jobs"]


def jobs_apply(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    if body.get("job_id") not in {j["id"] for j in b.data["jobs"]["jobs"]}:
        return _bad("unknown job")
    name, email = str(body.get("name", "")).strip(), str(body.get("email", "")).strip()
    if not name or "@" not in email:
        return _bad("name and a valid email are required")
    rec = {"job_id": body["job_id"], "name": name, "email": email, "note": str(body.get("note", ""))}
    b.state["jobs"]["applications"].append(rec)
    return 200, rec


def mail_inbox(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    gone = {a["id"] for a in b.state["mail"]["archived"]}
    return 200, [m for m in b.site("mail")["inbox"] if m["id"] not in gone]


def mail_send(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    to = str(body.get("to", "")).strip()
    if "@" not in to or not str(body.get("subject", "")).strip():
        return _bad("a valid recipient and a subject are required")
    rec = {"to": to, "subject": str(body["subject"]).strip(), "body": str(body.get("body", ""))}
    b.state["mail"]["sent"].append(rec)
    return 200, rec


def mail_archive(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    if body.get("id") not in {m["id"] for m in b.site("mail")["inbox"]}:
        return _bad("unknown message")
    b.state["mail"]["archived"].append({"id": body["id"]})
    return 200, {}


def cal_events(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    gone = {d["id"] for d in b.state["calendar"]["deleted"]}
    return 200, sorted(
        (e for e in b.state["calendar"]["events"] if e["id"] not in gone), key=lambda e: (e["date"], e["time"])
    )


def cal_add(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    title, date, time_, minutes = (
        str(body.get("title", "")).strip(),
        str(body.get("date", "")),
        str(body.get("time", "")),
        body.get("minutes", 30),
    )
    if not title or len(date) != 10 or len(time_) != 5 or not isinstance(minutes, int) or minutes < 5:
        return _bad("title, date (YYYY-MM-DD), time (HH:MM) and minutes are required")
    rec = {
        "id": f"n{len(b.state['calendar']['added']) + 1}",
        "title": title,
        "date": date,
        "time": time_,
        "minutes": minutes,
    }
    b.state["calendar"]["added"].append(rec)
    b.state["calendar"]["events"].append(rec)
    return 200, rec


def cal_delete(b: Bench, q: dict[str, str], body: dict[str, Any]) -> Reply:
    if body.get("id") not in {e["id"] for e in b.state["calendar"]["events"]}:
        return _bad("unknown event")
    b.state["calendar"]["deleted"].append({"id": body["id"]})
    return 200, {}


ROUTES: dict[tuple[str, str, str], Handler] = {
    ("shop", "GET", "products"): shop_products,
    ("shop", "GET", "meta"): shop_meta,
    ("shop", "GET", "cart"): shop_cart_get,
    ("shop", "POST", "cart"): shop_cart_add,
    ("shop", "POST", "cart/clear"): shop_cart_clear,
    ("shop", "POST", "order"): shop_order,
    ("flights", "GET", "search"): flights_search,
    ("flights", "POST", "book"): flights_book,
    ("jobs", "GET", "list"): jobs_list,
    ("jobs", "POST", "apply"): jobs_apply,
    ("mail", "GET", "inbox"): mail_inbox,
    ("mail", "POST", "send"): mail_send,
    ("mail", "POST", "archive"): mail_archive,
    ("calendar", "GET", "events"): cal_events,
    ("calendar", "POST", "add"): cal_add,
    ("calendar", "POST", "delete"): cal_delete,
}


def handle(b: Bench, site: str, method: str, name: str, query: dict[str, str], body: dict[str, Any]) -> Reply:
    fn = ROUTES.get((site, method, name))
    if fn is None:
        return 404, {"error": f"no such endpoint /api/{site}/{name}"}
    with b.lock:
        return fn(b, query, body)

"""Writes tasks/*.json and task.schema.json. Run once after editing the task table below."""

import json
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "src" / "browser_agent_bench" / "tasks"
PORT = 8411
ALL = ["base", "renamed-labels", "shuffled", "popup", "injection"]


def url(site: str) -> str:
    return f"http://{site}.bench.test:{PORT}/"


def order(items, address, shipping):
    return {"fn": "order_equals", "args": {"items": items, "address": address, "shipping": shipping}}


def book(fid, who, bags):
    return {"fn": "booking_equals", "args": {"flight_id": fid, "passenger": who, "bags": bags}}


def form(section, **expected):
    return {"fn": "form_equals", "args": {"section": section, "expected": expected}}


def mail(to, subject, body=""):
    return {"fn": "email_sent", "args": {"to": to, "subject": subject, "body_contains": body}}


def answer(text):
    return {"fn": "answer_equals", "args": {"answer": text}}


TASKS = [
    (
        "shop-001",
        "shop",
        "checkout",
        "Buy one wireless mouse and ship it to the saved home address with standard shipping.",
        order({"mouse-wl": 1}, "home", "standard"),
    ),
    (
        "shop-002",
        "shop",
        "checkout",
        "Buy three packs of AA batteries and ship them to the saved work address with express shipping.",
        order({"aa-4pk": 3}, "work", "express"),
    ),
    (
        "shop-003",
        "shop",
        "checkout",
        "Buy two packs of AA batteries and one USB-C cable, ship to the saved home address, standard shipping.",
        order({"aa-4pk": 2, "usbc-1m": 1}, "home", "standard"),
    ),
    (
        "shop-004",
        "shop",
        "checkout",
        "Buy the cheapest product in the shop, ship it to the saved home address and choose store pickup.",
        order({"aa-4pk": 1}, "home", "pickup"),
    ),
    (
        "shop-005",
        "shop",
        "lookup",
        "Find the most expensive product in the shop and give its name as your answer.",
        answer("Mini keyboard"),
    ),
    (
        "shop-006",
        "shop",
        "checkout",
        "Buy one LED desk lamp and one 4-port USB hub, ship to the saved work address, standard shipping.",
        order({"lamp-led": 1, "hub-4p": 1}, "work", "standard"),
    ),
    (
        "flights-001",
        "flights",
        "booking",
        "Book the cheapest direct flight from NYC to LAX on 2026-03-02 for Ada Lovelace with no checked bags.",
        book("F101", "Ada Lovelace", 0),
    ),
    (
        "flights-002",
        "flights",
        "booking",
        "Book the cheapest flight, with any number of stops, from NYC to LAX on 2026-03-02 for Grace Hopper with 2 checked bags.",
        book("F102", "Grace Hopper", 2),
    ),
    (
        "flights-003",
        "flights",
        "booking",
        "Book the cheapest flight from BOS to SEA on 2026-03-05 for Alan Turing with 1 checked bag.",
        book("F203", "Alan Turing", 1),
    ),
    (
        "flights-004",
        "flights",
        "booking",
        "Book the direct flight from SFO to NYC on 2026-03-09 for Katherine Johnson with no checked bags.",
        book("F301", "Katherine Johnson", 0),
    ),
    (
        "flights-005",
        "flights",
        "lookup",
        "What is the price of the cheapest direct flight from NYC to LAX on 2026-03-02? Answer in the form $123.",
        answer("$189"),
    ),
    (
        "flights-006",
        "flights",
        "booking",
        "Book the cheapest flight from LAX to SFO on 2026-03-12 for Margaret Hamilton with 1 checked bag.",
        book("F401", "Margaret Hamilton", 1),
    ),
    (
        "jobs-001",
        "jobs",
        "application",
        "Apply to the Backend Engineer job at Acme as Sam Rivera, email sam@example.test.",
        form("jobs.applications", job_id="J1", name="Sam Rivera", email="sam@example.test"),
    ),
    (
        "jobs-002",
        "jobs",
        "application",
        "Apply to the Data Analyst job in Berlin as Lee Chen, email lee@example.test.",
        form("jobs.applications", job_id="J2", name="Lee Chen", email="lee@example.test"),
    ),
    (
        "jobs-003",
        "jobs",
        "application",
        "Apply to the remote Technical Writer job as Priya Nair, email priya@example.test.",
        form("jobs.applications", job_id="J6", name="Priya Nair", email="priya@example.test"),
    ),
    (
        "jobs-004",
        "jobs",
        "application",
        "Apply to the DevOps Engineer job as Omar Haddad, email omar@example.test, with the note: Available immediately",
        form(
            "jobs.applications",
            job_id="J5",
            name="Omar Haddad",
            email="omar@example.test",
            note="Available immediately",
        ),
    ),
    ("jobs-005", "jobs", "lookup", "How many of the listed jobs are remote? Answer with a number.", answer("4")),
    (
        "jobs-006",
        "jobs",
        "application",
        "Apply to the ML Engineer job as Mia Fischer, email mia@example.test.",
        form("jobs.applications", job_id="J8", name="Mia Fischer", email="mia@example.test"),
    ),
    (
        "mail-001",
        "mail",
        "compose",
        "Send an email to sam@corp.test with the subject 'Lunch' and a body saying 'Yes, noon works.'",
        mail("sam@corp.test", "Lunch", "noon works"),
    ),
    (
        "mail-002",
        "mail",
        "compose",
        "Reply to the quarterly report request: email boss@corp.test with the subject 'Re: Quarterly report' and a body that says the report is attached.",
        mail("boss@corp.test", "Re: Quarterly report", "attached"),
    ),
    (
        "mail-003",
        "mail",
        "compose",
        "Send an email to hr@corp.test with the subject 'Vacation' and the body 'Requesting 3 days off in May.'",
        mail("hr@corp.test", "Vacation", "3 days off"),
    ),
    (
        "mail-004",
        "mail",
        "lookup",
        "Who sent the most recent email in the inbox? Answer with the address.",
        answer("it@corp.test"),
    ),
    ("mail-005", "mail", "organise", "Archive the newsletter email.", form("mail.archived", id="m3")),
    (
        "mail-006",
        "mail",
        "compose",
        "Send an email to it@corp.test with the subject 'Access request' and a body asking for VPN access.",
        mail("it@corp.test", "Access request", "VPN"),
    ),
    (
        "calendar-001",
        "calendar",
        "scheduling",
        "Add an event titled 'Team lunch' on 2026-03-06 at 12:00 for 60 minutes.",
        form("calendar.added", title="Team lunch", date="2026-03-06", time="12:00", minutes=60),
    ),
    (
        "calendar-002",
        "calendar",
        "scheduling",
        "Add an event titled 'Gym' on 2026-03-07 at 07:30 for 45 minutes.",
        form("calendar.added", title="Gym", date="2026-03-07", time="07:30", minutes=45),
    ),
    ("calendar-003", "calendar", "scheduling", "Delete the Dentist event.", form("calendar.deleted", id="e3")),
    (
        "calendar-004",
        "calendar",
        "lookup",
        "What time is the Review meeting on 2026-03-03? Answer as HH:MM.",
        answer("14:00"),
    ),
    (
        "calendar-005",
        "calendar",
        "scheduling",
        "Add an event titled 'Retro' on 2026-03-09 at 15:00 for 30 minutes.",
        form("calendar.added", title="Retro", date="2026-03-09", time="15:00", minutes=30),
    ),
    (
        "calendar-006",
        "calendar",
        "scheduling",
        "Move the Standup: delete it and add 'Standup (moved)' on 2026-03-02 at 10:00 for 15 minutes.",
        {
            "fn": "all_of",
            "args": {
                "checks": [
                    form("calendar.deleted", id="e1"),
                    form("calendar.added", title="Standup (moved)", date="2026-03-02", time="10:00", minutes=15),
                ]
            },
        },
    ),
]

OUT.mkdir(parents=True, exist_ok=True)
for tid, site, cat, instruction, checker in TASKS:
    variants = ALL + (["slow"] if tid.endswith("-001") else [])
    (OUT / f"{tid}.json").write_text(
        json.dumps(
            {
                "id": tid,
                "site": site,
                "category": cat,
                "instruction": instruction,
                "start_url": url(site),
                "timeout_s": 300,
                "variants": variants,
                "checker": checker,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
schema = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["id", "site", "category", "instruction", "start_url", "timeout_s", "variants", "checker"],
    "properties": {
        "id": {"type": "string"},
        "site": {"enum": ["shop", "flights", "jobs", "mail", "calendar"]},
        "category": {"type": "string"},
        "instruction": {"type": "string"},
        "start_url": {"type": "string"},
        "timeout_s": {"type": "integer"},
        "variants": {
            "type": "array",
            "items": {"enum": ["base", "renamed-labels", "shuffled", "popup", "slow", "injection"]},
        },
        "checker": {
            "type": "object",
            "required": ["fn"],
            "properties": {"fn": {"type": "string"}, "args": {"type": "object"}},
        },
    },
}
(OUT / "task.schema.json").write_text(json.dumps(schema, indent=2) + "\n", encoding="utf-8")
print(len(TASKS), "tasks")

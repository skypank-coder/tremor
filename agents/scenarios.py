"""Curated demo merge requests.

Each scenario is a real change against the fixture graph, chosen to show a distinct
behaviour of the pipeline — so a judge sees the *range* of the idea, not one canned
result:

  over-broad  → splits cleanly (−60% worst-case blast)        [the headline]
  coupled     → blast radii overlap; splitting wouldn't help  [honesty]
  routine     → small, contained, moderate risk               [the calm path]
  sparse      → low confidence → routed to a human (guard)    [safety]
"""

from __future__ import annotations

from .models import MRDiff, Scenario

SCENARIOS: list[Scenario] = [
    Scenario(
        id="overbroad",
        title="Over-broad MR",
        tag="Splittable −60%",
        subtitle="!482 — token rotation + gateway timeout + user pagination",
        narrative=(
            "Three unrelated changes bundled together. Tremor isolates the "
            "security-critical token rotation so it ships and reviews on its own — "
            "dropping the worst-case blast radius by 60%."
        ),
        changed_files=["auth/tokens.py", "api/gateway.py", "api/users.py"],
        changed_symbols=["issue_token", "Gateway.timeout", "list_users"],
    ),
    Scenario(
        id="coupled",
        title="Tightly-coupled refactor",
        tag="Can't split (honest)",
        subtitle="!503 — refactor session handling + auth middleware",
        narrative=(
            "session.py and middleware.py reach almost the same downstream graph, so "
            "splitting wouldn't shrink the blast. Tremor says so rather than inventing "
            "a meaningless split — and flags it critical."
        ),
        changed_files=["auth/session.py", "auth/middleware.py"],
        changed_symbols=["Session.rotate", "AuthMiddleware.verify"],
    ),
    Scenario(
        id="routine",
        title="Routine service tweak",
        tag="Moderate · contained",
        subtitle="!511 — billing rounding fix + notification copy",
        narrative=(
            "A small billing fix with notification and dashboard edits. Contained "
            "blast, moderate risk — Tremor green-lights it with a concise comment."
        ),
        changed_files=["api/billing.py", "services/notifications.py", "web/dashboard.tsx"],
        changed_symbols=["round_total", "send_receipt", "BillingWidget"],
    ),
    Scenario(
        id="sparse",
        title="Sparse / unfamiliar change",
        tag="Routes to a human",
        subtitle="!517 — new experimental module",
        narrative=(
            "A change to a file Orbit barely knows. Confidence is low, so the Reviewer "
            "guard refuses to post an authoritative map and files an issue for human "
            "review instead."
        ),
        changed_files=["experimental/new_feature.py"],
        changed_symbols=["Experiment.run"],
    ),
]

_BY_ID = {s.id: s for s in SCENARIOS}


def get_scenario(scenario_id: str) -> Scenario | None:
    return _BY_ID.get(scenario_id)


def scenario_to_diff(s: Scenario) -> MRDiff:
    return MRDiff(
        mr_ref=s.subtitle,
        title=s.title,
        changed_files=list(s.changed_files),
        changed_symbols=list(s.changed_symbols),
    )


def default_diff() -> MRDiff:
    return scenario_to_diff(SCENARIOS[0])

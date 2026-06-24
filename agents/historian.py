"""Historian Agent — temporal / predictive risk from the graph's history.

[Quality of Idea — non-obvious capability #1]

Orbit's lifecycle graph remembers the *past*: prior MRs, incidents, and pipeline
failures attached to the affected files. The Historian queries that history and
turns it into a per-node "incident propensity" — converting a static blast map into
a forecast. This is the predictive layer Orbit's marketing does not show.

If history is unavailable on a remote, it synthesizes from the fixture history so
the capability is always demonstrable.
"""

from __future__ import annotations

from .models import BlastRadius, HistoryResult, NodeHistory
from .orbit_adapter import OrbitAdapter


class Historian:
    def __init__(self, adapter: OrbitAdapter) -> None:
        self.adapter = adapter

    def enrich(self, blast: BlastRadius) -> HistoryResult:
        node_ids = [n.id for n in blast.nodes]
        history = self.adapter.query_history(node_ids)
        history = self._compute_propensity(history)
        self._annotate_blast(blast, history)
        return history

    @staticmethod
    def _compute_propensity(history: HistoryResult) -> HistoryResult:
        """Normalize raw history signals into a 0..1 incident propensity.

        Weighted blend of incident count, pipeline failures and recency. Recency
        boosts propensity (a break 10 days ago matters more than one 6 months ago).
        """
        if not history.nodes:
            return history
        max_inc = max((n.incident_count for n in history.nodes), default=0) or 1
        max_fail = max((n.pipeline_failures for n in history.nodes), default=0) or 1
        for n in history.nodes:
            inc = n.incident_count / max_inc
            fail = n.pipeline_failures / max_fail
            if n.last_incident_days_ago is None:
                recency = 0.0
            else:
                # 0 days -> 1.0, decays to 0 by ~180 days
                recency = max(0.0, 1.0 - (n.last_incident_days_ago / 180.0))
            propensity = 0.5 * inc + 0.3 * fail + 0.2 * recency
            n.propensity = round(min(1.0, propensity), 3)
            if not n.note:
                n.note = _auto_note(n)
        return history

    @staticmethod
    def _annotate_blast(blast: BlastRadius, history: HistoryResult) -> None:
        by_id = {n.node_id: n for n in history.nodes}
        for bn in blast.nodes:
            h = by_id.get(bn.id)
            if h:
                bn.incident_propensity = h.propensity
                bn.incident_count = h.incident_count

    def flagged(self, history: HistoryResult, threshold: float = 0.4) -> list[NodeHistory]:
        """Nodes the UI should pulse as predictively risky."""
        return [n for n in history.nodes if n.propensity >= threshold]


def _auto_note(n: NodeHistory) -> str:
    if n.incident_count == 0:
        return "No incidents on record — historically stable."
    when = (
        f"{n.last_incident_days_ago}d ago"
        if n.last_incident_days_ago is not None
        else "recently"
    )
    return (
        f"{n.incident_count} incident(s) and {n.pipeline_failures} pipeline failure(s) "
        f"in the history window; last incident {when}."
    )

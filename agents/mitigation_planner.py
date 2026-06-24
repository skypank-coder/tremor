"""Mitigation Planner Agent — concrete, checkable rollout plan.

[Impact]

Turns the blast graph into actions: the specific cross-repo owners the change
actually reaches (each with a one-line "why you're tagged"), tests to add, and a
staged deploy/rollout order derived from blast distance and historical fragility.
"""

from __future__ import annotations

from .models import (
    BlastRadius,
    HistoryResult,
    MitigationPlan,
    OwnerAsk,
    RiskScore,
)


class MitigationPlanner:
    def plan(
        self, blast: BlastRadius, risk: RiskScore, history: HistoryResult
    ) -> MitigationPlan:
        return MitigationPlan(
            owners_to_review=self._owners(blast),
            tests_to_add=self._tests(blast, history),
            deploy_sequence=self._deploy_sequence(blast),
            rollout_notes=self._notes(blast, risk),
        )

    def _owners(self, blast: BlastRadius) -> list[OwnerAsk]:
        gz = set(blast.ground_zero)
        seen: dict[str, OwnerAsk] = {}
        # nearest, highest-impact owners first
        for n in sorted(blast.nodes, key=lambda x: (x.distance, x.id)):
            if n.id in gz:
                continue
            for owner in n.owners:
                if owner in seen:
                    continue
                why = (
                    f"owns {n.label} ({n.team or 'unknown team'}), {n.distance} hop(s) "
                    f"from the change"
                )
                if n.security_sensitive:
                    why += " — security-sensitive"
                seen[owner] = OwnerAsk(owner=owner, team=n.team, reason=why)
        return list(seen.values())[:8]

    def _tests(self, blast: BlastRadius, history: HistoryResult) -> list[str]:
        tests: list[str] = []
        prone = {n.node_id for n in history.nodes if n.propensity >= 0.4}
        for n in blast.nodes:
            if n.id in prone:
                tests.append(
                    f"Add a regression test around {n.label} — historically incident-prone."
                )
        if blast.pipelines:
            tests.append(
                f"Run integration suite across {len(blast.pipelines)} affected pipeline(s) "
                "before merge."
            )
        if any(n.security_sensitive for n in blast.nodes):
            tests.append("Add an auth/authorization contract test on the security path.")
        if not tests:
            tests.append("Add a smoke test for the nearest downstream caller.")
        return tests[:6]

    def _deploy_sequence(self, blast: BlastRadius) -> list[str]:
        # deploy from the change outward, ring by ring
        rings: dict[int, list[str]] = {}
        for n in blast.nodes:
            rings.setdefault(n.distance, []).append(n.label)
        seq: list[str] = []
        for d in sorted(rings):
            label = "ground zero" if d == 0 else f"ring {d}"
            seq.append(f"Stage {label}: {', '.join(sorted(rings[d])[:5])}")
        return seq

    def _notes(self, blast: BlastRadius, risk: RiskScore) -> list[str]:
        notes = [
            f"Risk {risk.score}/100 ({risk.band}); {len(blast.teams)} team(s), "
            f"{len(blast.pipelines)} pipeline(s) impacted.",
        ]
        if risk.band in ("high", "critical"):
            notes.append("Recommend feature-flagging the change and a canary rollout.")
        if any(n.security_sensitive for n in blast.nodes):
            notes.append("Request a security review before merge (auth path touched).")
        return notes

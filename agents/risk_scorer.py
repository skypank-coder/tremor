"""Risk Scorer Agent — blast radius + history → 0-100 score with reasoning.

Deterministic and explainable: every factor returns its raw value, a 0..1
normalization, its weight, and its contribution, so the UI can show *why* the score
is what it is (factor bars). Weights live in `config.RiskWeights`.
"""

from __future__ import annotations

from .config import get_settings
from .models import BlastRadius, HistoryResult, RiskFactor, RiskScore

_SECURITY_HINTS = ("auth", "token", "session", "billing", "audit", "secret", "crypto")


def _band(score: int) -> str:
    if score >= 80:
        return "critical"
    if score >= 60:
        return "high"
    if score >= 35:
        return "moderate"
    return "low"


def _sat(value: float, full: float) -> float:
    """Saturating normalization: value/full capped at 1.0."""
    if full <= 0:
        return 0.0
    return min(1.0, value / full)


class RiskScorer:
    def __init__(self) -> None:
        self.weights = get_settings().risk_weights.normalized()

    def score(self, blast: BlastRadius, history: HistoryResult) -> RiskScore:
        gz = set(blast.ground_zero)
        downstream = [n for n in blast.nodes if n.id not in gz]
        n_callers = len(downstream)
        depth = blast.max_depth
        n_teams = len(blast.teams)
        n_pipes = len(blast.pipelines)
        n_security = sum(1 for n in blast.nodes if self._is_security(n.id, n.security_sensitive))
        avg_propensity = (
            sum(n.propensity for n in history.nodes) / len(history.nodes)
            if history.nodes
            else 0.0
        )

        factors = [
            self._factor(
                "downstream_callers", n_callers, _sat(n_callers, 15),
                f"{n_callers} downstream dependents reached",
            ),
            self._factor(
                "fanout_depth", depth, _sat(depth, 5),
                f"blast propagates {depth} hop(s) deep",
            ),
            self._factor(
                "security_paths", n_security, _sat(n_security, 4),
                f"{n_security} security/auth-sensitive node(s) on the path",
            ),
            self._factor(
                "teams_impacted", n_teams, _sat(n_teams, 5),
                f"{n_teams} distinct team(s) impacted",
            ),
            self._factor(
                "pipeline_fanout", n_pipes, _sat(n_pipes, 4),
                f"{n_pipes} pipeline(s) will re-run",
            ),
            self._factor(
                "incident_propensity", round(avg_propensity, 3), avg_propensity,
                f"avg historical incident propensity {avg_propensity:.2f}",
            ),
        ]

        raw_score = sum(f.contribution for f in factors)
        score = int(round(min(100.0, raw_score)))
        band = _band(score)
        confidence = self._confidence(blast, history)
        reasoning = self._reasoning(score, band, factors)
        return RiskScore(
            score=score,
            band=band,
            confidence=round(confidence, 3),
            factors=factors,
            reasoning=reasoning,
        )

    def _factor(self, name: str, raw: float, normalized: float, detail: str) -> RiskFactor:
        weight = self.weights[name]
        return RiskFactor(
            name=name,
            raw=raw,
            normalized=round(normalized, 3),
            weight=round(weight, 3),
            contribution=round(normalized * weight * 100, 2),
            detail=detail,
        )

    @staticmethod
    def _is_security(node_id: str, flagged: bool) -> bool:
        if flagged:
            return True
        low = node_id.lower()
        return any(h in low for h in _SECURITY_HINTS)

    @staticmethod
    def _confidence(blast: BlastRadius, history: HistoryResult) -> float:
        """How sure are we in this report? More graph + history coverage → higher.

        Drives the Reviewer router (comment vs. open issue).
        """
        if not blast.ground_zero:
            return 0.2
        coverage = _sat(blast.size, 6)  # did we actually reach a meaningful blast?
        hist_cov = _sat(len(history.nodes), 4)
        base = 0.55 + 0.30 * coverage + 0.15 * hist_cov
        return min(0.99, base)

    @staticmethod
    def _reasoning(score: int, band: str, factors: list[RiskFactor]) -> str:
        top = sorted(factors, key=lambda f: f.contribution, reverse=True)[:2]
        drivers = "; ".join(f"{f.name.replace('_', ' ')} ({f.detail})" for f in top)
        return (
            f"Risk {score}/100 ({band}). Primary drivers: {drivers}. "
            "Score is a weighted blend of blast geometry, teams/pipelines impacted, "
            "security exposure, and historical incident propensity."
        )

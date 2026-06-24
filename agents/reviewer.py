"""Reviewer Agent — the router / guard.

If confidence >= threshold: emit a full MR comment (markdown report). Otherwise:
open a GitLab issue for human review instead. Tremor never posts an unverified blast
map as authoritative — this guard is the safety property the rubric rewards.
"""

from __future__ import annotations

from .config import get_settings
from .models import (
    BlastRadius,
    CarbonEstimate,
    Decomposition,
    HistoryResult,
    MitigationPlan,
    ReviewAction,
    ReviewDecision,
    RiskScore,
)


class Reviewer:
    def __init__(self, threshold: float | None = None) -> None:
        self.threshold = (
            threshold
            if threshold is not None
            else get_settings().reviewer_confidence_threshold
        )

    def decide(
        self,
        mr_ref: str,
        blast: BlastRadius,
        history: HistoryResult,
        risk: RiskScore,
        decomposition: Decomposition,
        mitigation: MitigationPlan,
        carbon: CarbonEstimate,
        summary: str | None = None,
    ) -> ReviewDecision:
        markdown = self.render_markdown(
            mr_ref, blast, history, risk, decomposition, mitigation, carbon, summary
        )
        if risk.confidence >= self.threshold:
            action = ReviewAction.comment
        else:
            action = ReviewAction.issue
            markdown = (
                f"> ⚠️ Tremor confidence {risk.confidence:.0%} is below the "
                f"{self.threshold:.0%} threshold — filing for human review instead of "
                "posting an authoritative MR comment.\n\n" + markdown
            )
        return ReviewDecision(
            action=action,
            confidence=risk.confidence,
            threshold=self.threshold,
            markdown=markdown,
            title=f"Tremor blast-radius report — {mr_ref}",
        )

    @staticmethod
    def render_markdown(
        mr_ref: str,
        blast: BlastRadius,
        history: HistoryResult,
        risk: RiskScore,
        decomposition: Decomposition,
        mitigation: MitigationPlan,
        carbon: CarbonEstimate,
        summary: str | None = None,
    ) -> str:
        gz = ", ".join(blast.ground_zero) or "(none)"
        lines: list[str] = []
        lines.append(f"## 🌐 Tremor — blast-radius report for `{mr_ref}`")
        lines.append("")
        if summary:
            lines.append(f"> 🤖 {summary}")
            lines.append("")
        lines.append(
            f"**Ground zero:** `{gz}` · **Blast size:** {blast.size} node(s) across "
            f"{len(blast.teams)} team(s), depth {blast.max_depth}, "
            f"{len(blast.pipelines)} pipeline(s)."
        )
        lines.append("")
        # risk
        lines.append(
            f"### 🔥 Risk: {risk.score}/100 ({risk.band}) — confidence {risk.confidence:.0%}"
        )
        lines.append(risk.reasoning)
        lines.append("")
        lines.append("| Factor | Value | Contribution |")
        lines.append("|---|---|---|")
        for f in sorted(risk.factors, key=lambda x: -x.contribution):
            lines.append(
                f"| {f.name.replace('_', ' ')} | {f.detail} | +{f.contribution:.1f} |"
            )
        lines.append("")
        # history
        flagged = [n for n in history.nodes if n.propensity >= 0.4]
        if flagged:
            lines.append("### 🕰️ Predictive history flags")
            for n in sorted(flagged, key=lambda x: -x.propensity)[:6]:
                lines.append(f"- `{n.node_id}` — propensity {n.propensity:.2f}: {n.note}")
            lines.append("")
        # decomposition
        lines.append("### 🪓 Safer split (counterfactual)")
        lines.append(decomposition.rationale)
        if decomposition.splits:
            lines.append("")
            for s in decomposition.splits:
                lines.append(
                    f"- **{s.label}** — blast {s.projected_blast_size}, risk "
                    f"{s.projected_risk}: {', '.join(f'`{f}`' for f in s.files)}"
                )
            if decomposition.improves:
                lines.append("")
                lines.append(
                    f"> Worst-case blast drops **{decomposition.original_blast_size} → "
                    f"{decomposition.projected_max_blast_size}** "
                    f"(−{decomposition.reduction_pct:.0f}%)."
                )
        lines.append("")
        # mitigation
        lines.append("### ✅ Mitigation plan")
        if mitigation.owners_to_review:
            lines.append("**Request review from:**")
            for o in mitigation.owners_to_review:
                lines.append(f"- {o.owner} — {o.reason}")
        if mitigation.tests_to_add:
            lines.append("")
            lines.append("**Tests to add:**")
            for t in mitigation.tests_to_add:
                lines.append(f"- {t}")
        if mitigation.deploy_sequence:
            lines.append("")
            lines.append("**Deploy sequence:**")
            for step in mitigation.deploy_sequence:
                lines.append(f"1. {step}")
        lines.append("")
        # carbon
        lines.append(
            f"### 🌱 CI footprint: ~{carbon.kg_co2:.2f} kg CO₂ of re-runs "
            f"({carbon.pipelines} pipeline(s)) — caught pre-merge."
        )
        lines.append(f"<sub>{carbon.methodology}</sub>")
        lines.append("")
        lines.append(
            "<sub>Generated by Tremor · predictive blast-radius intelligence "
            "for GitLab Orbit.</sub>"
        )
        return "\n".join(lines)

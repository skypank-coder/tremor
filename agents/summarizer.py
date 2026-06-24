"""Optional LLM executive summary for the MR comment.

Uses the configured LLM (Groq by default) to write a 1–2 sentence reviewer-facing
summary of the blast report. Returns ``None`` when no LLM is configured, in which
case the Reviewer simply omits the AI summary section — the deterministic report is
always complete on its own.
"""

from __future__ import annotations

from .llm import complete
from .models import BlastRadius, Decomposition, RiskScore

_SYSTEM = (
    "You are Tremor, a senior reviewer summarising a merge request's blast-radius "
    "analysis for engineers. Be concise, concrete, and non-alarmist. One to two "
    "sentences. No preamble, no markdown headings."
)


def executive_summary(
    mr_ref: str, blast: BlastRadius, risk: RiskScore, decomposition: Decomposition
) -> str | None:
    split = (
        f"A safer split drops the worst-case blast {decomposition.original_blast_size}→"
        f"{decomposition.projected_max_blast_size} ({decomposition.reduction_pct:.0f}% lower)."
        if decomposition.splits and decomposition.improves
        else "No beneficial split was found."
    )
    prompt = (
        f"Merge request: {mr_ref}\n"
        f"Blast radius: {blast.size} downstream nodes across {len(blast.teams)} teams, "
        f"{len(blast.pipelines)} pipelines, depth {blast.max_depth}.\n"
        f"Risk: {risk.score}/100 ({risk.band}). {risk.reasoning}\n"
        f"Decomposition: {split}\n\n"
        "Write the summary."
    )
    return complete(_SYSTEM, prompt, max_tokens=160)

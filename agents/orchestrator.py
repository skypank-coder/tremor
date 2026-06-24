"""Orchestrator — the Duo flow that wires every agent together.

Two entry points:
  * ``run(diff)``    — synchronous; returns the full typed ``BlastReport``.
  * ``stream(diff)`` — async generator of SSE events so the 3D dashboard animates
                       in lockstep with live agent progress.

Event sequence:
  flow_started → agent_started(cartographer) → node_discovered* → edge_traversed*
  → blast_ready → agent_started(historian) → history_flagged* → agent_started(risk)
  → risk_scored → agent_started(decomposer) → decomposition_ready
  → agent_started(planner) → plan_ready → agent_started(reviewer) → review_ready → done
"""

from __future__ import annotations

import argparse
import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any

from .cartographer import Cartographer
from .config import get_settings
from .decomposer import Decomposer
from .historian import Historian
from .mitigation_planner import MitigationPlanner
from .models import BlastReport, MRDiff
from .orbit_adapter import OrbitAdapter, make_adapter
from .reviewer import Reviewer
from .risk_scorer import RiskScorer
from .summarizer import executive_summary

# A realistic demo MR: a security change bundled with unrelated edits — exactly the
# kind of over-broad MR the Decomposer can split.
DEMO_DIFF = MRDiff(
    mr_ref="!482 — token rotation + gateway timeout + user pagination",
    title="Rotate auth tokens, add gateway timeout, paginate users",
    changed_files=[
        "auth/tokens.py",   # security-critical: token rotation
        "api/gateway.py",   # unrelated: request timeout tweak
        "api/users.py",     # unrelated: pagination
    ],
    changed_symbols=["issue_token", "Gateway.timeout", "list_users"],
)


def _sse(event: str, data: dict[str, Any]) -> dict[str, Any]:
    return {"event": event, "data": data}


class Orchestrator:
    def __init__(self, adapter: OrbitAdapter | None = None) -> None:
        self.adapter = adapter or make_adapter()
        self.cartographer = Cartographer(self.adapter)
        self.historian = Historian(self.adapter)
        self.risk_scorer = RiskScorer()
        self.decomposer = Decomposer(self.adapter)
        self.planner = MitigationPlanner()
        self.reviewer = Reviewer()

    # ---- synchronous full run ----------------------------------------------

    def run(self, diff: MRDiff | None = None) -> BlastReport:
        from server.carbon import estimate_carbon

        diff = diff or DEMO_DIFF
        blast = self.cartographer.map_blast(diff)
        history = self.historian.enrich(blast)
        risk = self.risk_scorer.score(blast, history)
        decomposition = self.decomposer.propose(diff, blast, risk, history)
        mitigation = self.planner.plan(blast, risk, history)
        carbon = estimate_carbon(len(blast.pipelines))
        summary = executive_summary(diff.mr_ref, blast, risk, decomposition)
        review = self.reviewer.decide(
            diff.mr_ref, blast, history, risk, decomposition, mitigation, carbon, summary
        )
        return BlastReport(
            mr_ref=diff.mr_ref,
            blast=blast,
            history=history,
            risk=risk,
            decomposition=decomposition,
            mitigation=mitigation,
            carbon=carbon,
            review=review,
        )

    # ---- async SSE stream ---------------------------------------------------

    async def stream(
        self, diff: MRDiff | None = None, pace: float = 0.12
    ) -> AsyncIterator[dict[str, Any]]:
        from server.carbon import estimate_carbon

        diff = diff or DEMO_DIFF
        transport = self.adapter.transport

        yield _sse("flow_started", {"mr_ref": diff.mr_ref, "transport": transport,
                                    "changed_files": diff.changed_files})
        await _nap(pace)

        # 1) Cartographer
        yield _sse("agent_started", {"agent": "cartographer",
                                     "message": f"Querying Orbit ({transport}) for blast radius…"})
        blast = self.cartographer.map_blast(diff)
        # stream ring by ring so the shockwave propagates in the UI
        for node in sorted(blast.nodes, key=lambda n: (n.distance, n.id)):
            yield _sse("node_discovered", {"node": node.model_dump()})
            await _nap(pace / 3)
        for edge in blast.edges:
            yield _sse("edge_traversed", {"edge": edge.model_dump()})
            await _nap(pace / 6)
        yield _sse("blast_ready", {"blast": blast.model_dump()})
        await _nap(pace)

        # 2) Historian
        yield _sse("agent_started", {"agent": "historian",
                                     "message": "Reading lifecycle history for affected nodes…"})
        history = self.historian.enrich(blast)
        for flagged in self.historian.flagged(history):
            yield _sse("history_flagged", {"node": flagged.model_dump()})
            await _nap(pace / 2)
        yield _sse("history_ready", {"history": history.model_dump()})
        await _nap(pace)

        # 3) Risk Scorer
        yield _sse("agent_started", {"agent": "risk_scorer",
                                     "message": "Scoring incident risk…"})
        risk = self.risk_scorer.score(blast, history)
        yield _sse("risk_scored", {"risk": risk.model_dump()})
        await _nap(pace)

        # 4) Decomposer
        yield _sse("agent_started", {"agent": "decomposer",
                                     "message": "Computing a safer split…"})
        decomposition = self.decomposer.propose(diff, blast, risk, history)
        yield _sse("decomposition_ready", {"decomposition": decomposition.model_dump()})
        await _nap(pace)

        # 5) Mitigation Planner
        yield _sse("agent_started", {"agent": "mitigation_planner",
                                     "message": "Drafting the mitigation plan…"})
        mitigation = self.planner.plan(blast, risk, history)
        carbon = estimate_carbon(len(blast.pipelines))
        yield _sse("plan_ready", {"mitigation": mitigation.model_dump(),
                                  "carbon": carbon.model_dump()})
        await _nap(pace)

        # 6) Reviewer (router/guard)
        yield _sse("agent_started", {"agent": "reviewer",
                                     "message": "Routing: comment vs. issue…"})
        summary = await asyncio.to_thread(
            executive_summary, diff.mr_ref, blast, risk, decomposition
        )
        review = self.reviewer.decide(
            diff.mr_ref, blast, history, risk, decomposition, mitigation, carbon, summary
        )
        yield _sse("review_ready", {"review": review.model_dump()})

        report = BlastReport(
            mr_ref=diff.mr_ref, blast=blast, history=history, risk=risk,
            decomposition=decomposition, mitigation=mitigation, carbon=carbon, review=review,
        )
        yield _sse("done", {"report": report.model_dump()})


async def _nap(seconds: float) -> None:
    if seconds > 0:
        await asyncio.sleep(seconds)


def _main() -> None:
    parser = argparse.ArgumentParser(description="Tremor orchestrator")
    parser.add_argument(
        "--seed", action="store_true", help="run the demo flow and print the report"
    )
    parser.add_argument("--transport", default=None, help="override ORBIT_TRANSPORT")
    args = parser.parse_args()
    adapter = make_adapter(args.transport) if args.transport else make_adapter()
    report = Orchestrator(adapter).run()
    if args.seed:
        print(json.dumps(json.loads(report.model_dump_json()), indent=2))
    else:
        r = report
        print(f"Tremor — {r.mr_ref}")
        print(f"  transport: {r.blast.transport} (configured: {get_settings().orbit_transport})")
        print(f"  blast: {r.blast.size} nodes, depth {r.blast.max_depth}, "
              f"{len(r.blast.teams)} teams, {len(r.blast.pipelines)} pipelines")
        print(f"  risk: {r.risk.score}/100 ({r.risk.band}), confidence {r.risk.confidence:.0%}")
        print(f"  decomposition: {r.decomposition.original_blast_size} -> "
              f"{r.decomposition.projected_max_blast_size} "
              f"(-{r.decomposition.reduction_pct:.0f}%), {len(r.decomposition.splits)} splits")
        print(f"  carbon: {r.carbon.kg_co2:.2f} kg CO2")
        print(f"  review action: {r.review.action.value} (confidence "
              f"{r.review.confidence:.0%} vs threshold {r.review.threshold:.0%})")


if __name__ == "__main__":
    _main()

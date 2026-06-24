"""Decomposer Agent — counterfactual: propose a safer way to split the MR.

[Quality of Idea — non-obvious capability #2; the headline differentiator]

Reasons over the blast graph to split the changed files into 2-3 smaller MRs that
minimize the *combined* blast radius and isolate the high-risk subgraph. For each
proposed split it projects the NEW (smaller) blast radius by re-running the
Cartographer on that subset. The winning strategy is the one whose worst single
split has the smallest blast — proving the change can ship more safely.

This reveals a use case Orbit does not showcase: the graph isn't just a map, it's a
planning surface. In the demo, applying a proposal makes the 3D graph re-arrange and
the shockwave visibly shrink.
"""

from __future__ import annotations

from itertools import combinations

from .cartographer import Cartographer
from .config import get_settings
from .historian import Historian
from .models import (
    BlastRadius,
    Decomposition,
    HistoryResult,
    MRDiff,
    RiskScore,
    SplitProposal,
)
from .orbit_adapter import OrbitAdapter
from .risk_scorer import RiskScorer

_SECURITY_HINTS = ("auth", "token", "session", "billing", "audit", "secret", "crypto")


class Decomposer:
    def __init__(self, adapter: OrbitAdapter) -> None:
        self.adapter = adapter
        self.cartographer = Cartographer(adapter)
        self.historian = Historian(adapter)
        self.risk_scorer = RiskScorer()
        self.max_splits = get_settings().decomposer_max_splits

    def propose(
        self, diff: MRDiff, blast: BlastRadius, risk: RiskScore, history: HistoryResult
    ) -> Decomposition:
        files = list(diff.changed_files)
        original = Decomposition(
            original_blast_size=blast.size,
            original_risk=risk.score,
            splits=[],
            projected_max_blast_size=blast.size,
            reduction_pct=0.0,
            rationale="Single file changed — already minimal; no split needed."
            if len(files) <= 1
            else "",
        )
        if len(files) <= 1:
            return original

        propensity = {n.node_id: n.propensity for n in history.nodes}
        changed = set(files)
        candidates = self._candidate_groupings(files, propensity, changed)

        best: tuple[float, list[list[str]]] | None = None
        for grouping in candidates:
            projected = [self._project(g, changed) for g in grouping]
            worst = max(p[0] for p in projected)
            if best is None or worst < best[0]:
                best = (worst, grouping)

        worst_blast, grouping = best
        splits = self._build_splits(grouping, propensity, changed)
        reduction = (
            round(100.0 * (blast.size - worst_blast) / blast.size, 1) if blast.size else 0.0
        )
        return Decomposition(
            original_blast_size=blast.size,
            original_risk=risk.score,
            splits=splits,
            projected_max_blast_size=int(worst_blast),
            reduction_pct=max(0.0, reduction),
            rationale=self._rationale(blast.size, worst_blast, reduction, splits),
        )

    # ---- grouping strategies ------------------------------------------------

    def _candidate_groupings(
        self, files: list[str], propensity: dict[str, float], changed: set[str]
    ) -> list[list[list[str]]]:
        """Generate a few sensible groupings; the projector picks the best."""
        candidates: list[list[list[str]]] = []

        # Strategy A — isolate the high-risk (security / incident-prone) files.
        risky = [f for f in files if self._is_risky(f, propensity)]
        safe = [f for f in files if f not in risky]
        if risky and safe:
            candidates.append([risky, safe])

        # Strategy B — partition by overlap of individual blast subgraphs (cluster
        # files that hit the same downstream so each MR is self-contained).
        candidates.append(self._cluster_by_overlap(files, changed))

        # Strategy C — brute-force balanced 2- and 3-way partitions for small sets.
        if 2 <= len(files) <= 6:
            candidates.extend(self._balanced_partitions(files))

        # de-dupe (by frozenset-of-frozensets) and drop trivial single-group ones
        uniq: dict[frozenset, list[list[str]]] = {}
        for g in candidates:
            g = [grp for grp in g if grp]
            if len(g) < 2 or len(g) > self.max_splits:
                continue
            key = frozenset(frozenset(grp) for grp in g)
            uniq.setdefault(key, g)
        return list(uniq.values()) or [[[f] for f in files][: self.max_splits]]

    def _cluster_by_overlap(self, files: list[str], changed: set[str]) -> list[list[str]]:
        blasts = {f: self._blast_ids(f, changed) for f in files}
        groups: list[list[str]] = []
        group_sets: list[set[str]] = []
        for f in files:
            placed = False
            for i, gs in enumerate(group_sets):
                if blasts[f] & gs:
                    groups[i].append(f)
                    group_sets[i] |= blasts[f]
                    placed = True
                    break
            if not placed:
                groups.append([f])
                group_sets.append(set(blasts[f]))
        # merge down to max_splits, smallest first
        while len(groups) > self.max_splits:
            groups.sort(key=len)
            groups[0].extend(groups[1])
            del groups[1]
        return groups

    def _balanced_partitions(self, files: list[str]) -> list[list[list[str]]]:
        out: list[list[list[str]]] = []
        n = len(files)
        for k in range(1, n // 2 + 1):
            for combo in combinations(files, k):
                a = list(combo)
                b = [f for f in files if f not in combo]
                if a and b:
                    out.append([a, b])
        return out[:24]  # keep it bounded

    # ---- projection ---------------------------------------------------------

    def _project(self, group: list[str], changed: set[str]) -> tuple[int, BlastRadius]:
        """Blast size of a split, counting only nodes outside the full changed set.

        Excluding *all* originally-changed files (not just this group's seeds) keeps
        splits comparable to the combined MR — otherwise a sibling changed file
        would be miscounted as downstream blast.
        """
        blast = self.cartographer.map_blast(MRDiff(mr_ref="split", changed_files=group))
        size = sum(1 for n in blast.nodes if n.id not in changed)
        return size, blast

    def _blast_ids(self, f: str, changed: set[str]) -> set[str]:
        blast = self.cartographer.map_blast(MRDiff(mr_ref="probe", changed_files=[f]))
        return {n.id for n in blast.nodes if n.id not in changed}

    # ---- presentation -------------------------------------------------------

    def _build_splits(
        self, grouping: list[list[str]], propensity: dict[str, float], changed: set[str]
    ) -> list[SplitProposal]:
        splits: list[SplitProposal] = []
        ordered = sorted(grouping, key=lambda g: -self._group_risk(g, propensity))
        for i, group in enumerate(ordered, 1):
            size, blast = self._project(group, changed)
            history = self.historian.enrich(blast)
            risk = self.risk_scorer.score(blast, history)
            risky = self._group_risk(group, propensity) > 0
            label = (
                f"MR {i}: isolate high-risk change"
                if i == 1 and risky
                else f"MR {i}: lower-risk follow-up"
            )
            splits.append(
                SplitProposal(
                    label=label,
                    files=sorted(group),
                    rationale=self._split_rationale(group, size, risky),
                    projected_blast_size=size,
                    projected_risk=risk.score,
                )
            )
        return splits

    def _group_risk(self, group: list[str], propensity: dict[str, float]) -> float:
        return sum(propensity.get(f, 0.0) + (1.0 if self._is_security(f) else 0.0) for f in group)

    def _is_risky(self, f: str, propensity: dict[str, float]) -> bool:
        return self._is_security(f) or propensity.get(f, 0.0) >= 0.4

    @staticmethod
    def _is_security(f: str) -> bool:
        low = f.lower()
        return any(h in low for h in _SECURITY_HINTS)

    @staticmethod
    def _split_rationale(group: list[str], size: int, risky: bool) -> str:
        kind = "security-sensitive" if risky else "lower-risk"
        return (
            f"Groups {len(group)} {kind} file(s); ships with a blast radius of "
            f"{size} node(s), reviewable in isolation."
        )

    @staticmethod
    def _rationale(
        original: int, worst: float, reduction: float, splits: list[SplitProposal]
    ) -> str:
        if worst >= original:
            return (
                "These files are tightly coupled through the graph — splitting does not "
                "shrink the blast radius, so shipping as one reviewed MR is reasonable."
            )
        return (
            f"Splitting into {len(splits)} MRs drops the worst-case blast radius from "
            f"{original} to {int(worst)} node(s) (-{reduction:.0f}%). The high-risk "
            "subgraph is isolated so it can be reviewed and rolled out on its own."
        )

"""Cartographer Agent — Orbit query → structured blast radius.

Calls `get_graph_schema()` once, then `query_graph(...)`, which the adapter renders
into Orbit's real wire format — the traversal DSL for REST/CLI/MCP, or SQL over
`gl_definition`/`gl_edge` for Orbit Local (see `orbit_query.py`). It then performs a
bounded BFS over the returned subgraph to compute each affected node's distance from
ground zero, the pipelines triggered, the teams hit, and ownership. Output is a typed
`BlastRadius`, not prose.
"""

from __future__ import annotations

from collections import deque

from .config import get_settings
from .models import (
    BlastNode,
    BlastRadius,
    EdgeKind,
    GraphEdge,
    GraphResult,
    MRDiff,
)
from .orbit_adapter import OrbitAdapter

# Dependency edges where impact flows from a changed node to the things that USE it
# (i.e. traversed in reverse: target == changed → source is impacted).
_DEP_EDGES = {EdgeKind.calls, EdgeKind.imports, EdgeKind.depends_on}

# Descriptive label for the traversal. The adapter renders the actual Orbit
# request (traversal DSL or gl_definition/gl_edge SQL); Tremor then BFS-bounds the
# returned subgraph to `depth` hops from the changed seeds.
BLAST_QUERY = "orbit:traversal Definition+Edge → BFS depth $depth from changed seeds"


class Cartographer:
    def __init__(self, adapter: OrbitAdapter) -> None:
        self.adapter = adapter
        self.settings = get_settings()

    def map_blast(self, diff: MRDiff, max_depth: int | None = None) -> BlastRadius:
        depth = max_depth or self.settings.blast_max_depth
        # 1) discover the graph shape (one schema call, as specified)
        self.adapter.get_graph_schema()
        # 2) pull the traversal subgraph from Orbit
        seeds = self._resolve_seeds(diff)
        params = {"seeds": seeds, "depth": depth}
        if self.settings.orbit_path_prefix:
            params["path_prefix"] = self.settings.orbit_path_prefix
        graph = self.adapter.query_graph(BLAST_QUERY, params)
        # 3) BFS to compute distances + assemble the typed blast radius
        return self._build(graph, seeds, depth)

    def _resolve_seeds(self, diff: MRDiff) -> list[str]:
        """Map changed file paths to graph node ids."""
        return list(diff.changed_files) if diff.changed_files else []

    def _build(self, graph: GraphResult, seeds: list[str], depth: int) -> BlastRadius:
        nodes_by_id = {n.id: n for n in graph.nodes}
        # adjacency: for dependency edges, reverse (target -> sources that use it);
        # for triggers, forward (file -> pipeline).
        rev_dep: dict[str, list[str]] = {}
        fwd_trigger: dict[str, list[str]] = {}
        for e in graph.edges:
            if e.kind in _DEP_EDGES:
                rev_dep.setdefault(e.target, []).append(e.source)
            elif e.kind == EdgeKind.triggers:
                fwd_trigger.setdefault(e.source, []).append(e.target)

        valid_seeds = [s for s in seeds if s in nodes_by_id]
        dist: dict[str, int] = {s: 0 for s in valid_seeds}
        q: deque[str] = deque(valid_seeds)
        blast_edges: list[GraphEdge] = []
        pipelines: set[str] = set()

        while q:
            cur = q.popleft()
            d = dist[cur]
            # pipelines triggered by anything in the blast (incl. ground zero)
            for pid in fwd_trigger.get(cur, []):
                pipelines.add(pid)
                blast_edges.append(GraphEdge(source=cur, target=pid, kind=EdgeKind.triggers))
            if d >= depth:
                continue
            for dependent in rev_dep.get(cur, []):
                blast_edges.append(
                    GraphEdge(source=dependent, target=cur, kind=EdgeKind.depends_on)
                )
                if dependent not in dist:
                    dist[dependent] = d + 1
                    q.append(dependent)

        # A pipeline sits in the same ring as the nearest file that triggers it,
        # so the depth bound governs the whole blast (not just dependency hops).
        for e in blast_edges:
            if e.kind == EdgeKind.triggers:
                sd = dist.get(e.source, 0)
                if e.target not in dist or sd < dist[e.target]:
                    dist[e.target] = sd

        blast_nodes: list[BlastNode] = []
        teams: set[str] = set()
        for nid, d in dist.items():
            gn = nodes_by_id.get(nid)
            if gn is None:
                continue
            if gn.team:
                teams.add(gn.team)
            blast_nodes.append(
                BlastNode(
                    id=gn.id,
                    label=gn.label,
                    kind=gn.kind,
                    path=gn.path,
                    distance=d,
                    owners=gn.owners,
                    team=gn.team,
                    security_sensitive=gn.security_sensitive,
                )
            )

        blast_nodes.sort(key=lambda n: (n.distance, n.id))
        return BlastRadius(
            ground_zero=valid_seeds,
            nodes=blast_nodes,
            edges=blast_edges,
            pipelines=sorted(pipelines),
            teams=sorted(teams),
            max_depth=max(dist.values()) if dist else 0,
            transport=graph.transport,
        )

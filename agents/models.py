"""Shared pydantic types for the Tremor agent pipeline.

The core data type is `BlastRadius` — a typed graph (nodes + typed edges + ownership)
rather than prose. Every agent reads/writes these models so the pipeline stays
strongly typed end to end.
"""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field

# ──────────────────────────── Orbit graph primitives ────────────────────────


class NodeKind(str, Enum):
    file = "file"
    function = "function"
    service = "service"
    pipeline = "pipeline"
    module = "module"


class EdgeKind(str, Enum):
    calls = "calls"
    imports = "imports"
    depends_on = "depends_on"
    triggers = "triggers"  # path -> pipeline
    owns = "owns"  # team/owner -> node


class GraphSchema(BaseModel):
    """What Orbit's `get_graph_schema` returns: the shape of the lifecycle graph."""

    node_kinds: list[str]
    edge_kinds: list[str]
    properties: dict[str, list[str]] = Field(default_factory=dict)
    source: str = "orbit"  # which transport produced this


class GraphNode(BaseModel):
    id: str
    label: str
    kind: NodeKind = NodeKind.file
    path: str | None = None
    owners: list[str] = Field(default_factory=list)
    team: str | None = None
    security_sensitive: bool = False


class GraphEdge(BaseModel):
    source: str
    target: str
    kind: EdgeKind = EdgeKind.depends_on


class GraphResult(BaseModel):
    """Raw result of an Orbit `query_graph` traversal."""

    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    transport: str = "local"


# ──────────────────────────── Blast radius ──────────────────────────────────


class BlastNode(BaseModel):
    """A node within the blast radius, annotated with its distance from ground zero."""

    id: str
    label: str
    kind: NodeKind
    path: str | None = None
    distance: int = 0  # graph hops from the changed node (0 = ground zero)
    owners: list[str] = Field(default_factory=list)
    team: str | None = None
    security_sensitive: bool = False
    incident_propensity: float = 0.0  # 0..1, filled by Historian
    incident_count: int = 0


class BlastRadius(BaseModel):
    """The structured blast graph the Cartographer produces."""

    ground_zero: list[str]  # ids of the changed nodes
    nodes: list[BlastNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    pipelines: list[str] = Field(default_factory=list)
    teams: list[str] = Field(default_factory=list)
    max_depth: int = 0
    transport: str = "local"

    @property
    def size(self) -> int:
        """Blast size = affected nodes excluding ground zero."""
        gz = set(self.ground_zero)
        return sum(1 for n in self.nodes if n.id not in gz)


# ──────────────────────────── History (Historian) ───────────────────────────


class NodeHistory(BaseModel):
    node_id: str
    incident_count: int = 0
    pipeline_failures: int = 0
    recent_mrs: int = 0
    last_incident_days_ago: int | None = None
    propensity: float = 0.0  # 0..1 normalized incident propensity
    note: str = ""


class HistoryResult(BaseModel):
    nodes: list[NodeHistory] = Field(default_factory=list)
    window_days: int = 180
    source: str = "fixture"


# ──────────────────────────── Risk (Risk Scorer) ────────────────────────────


class RiskFactor(BaseModel):
    name: str
    raw: float  # the raw measured value (e.g. 12 callers)
    normalized: float  # 0..1
    weight: float  # 0..1
    contribution: float  # normalized * weight * 100
    detail: str = ""


class RiskScore(BaseModel):
    score: int  # 0..100
    band: str  # low | moderate | high | critical
    confidence: float  # 0..1
    factors: list[RiskFactor] = Field(default_factory=list)
    reasoning: str = ""


# ──────────────────────────── Decomposition (Decomposer) ────────────────────


class SplitProposal(BaseModel):
    label: str
    files: list[str]
    rationale: str
    projected_blast_size: int
    projected_risk: int


class Decomposition(BaseModel):
    original_blast_size: int
    original_risk: int
    splits: list[SplitProposal] = Field(default_factory=list)
    projected_max_blast_size: int = 0  # the largest single split (the new "worst case")
    reduction_pct: float = 0.0
    rationale: str = ""

    @property
    def improves(self) -> bool:
        return self.projected_max_blast_size < self.original_blast_size


# ──────────────────────────── Mitigation (Planner) ──────────────────────────


class OwnerAsk(BaseModel):
    owner: str
    team: str | None = None
    reason: str


class MitigationPlan(BaseModel):
    owners_to_review: list[OwnerAsk] = Field(default_factory=list)
    tests_to_add: list[str] = Field(default_factory=list)
    deploy_sequence: list[str] = Field(default_factory=list)
    rollout_notes: list[str] = Field(default_factory=list)


# ──────────────────────────── Carbon (Impact) ───────────────────────────────


class CarbonEstimate(BaseModel):
    pipelines: int
    avg_job_minutes: float
    gco2_per_minute: float
    grams_co2: float
    kg_co2: float
    methodology: str


# ──────────────────────────── Reviewer routing ──────────────────────────────


class ReviewAction(str, Enum):
    comment = "comment"  # high confidence -> post MR comment
    issue = "issue"  # low confidence -> open issue for human review


class ReviewDecision(BaseModel):
    action: ReviewAction
    confidence: float
    threshold: float
    markdown: str
    title: str = "Tremor blast-radius report"


# ──────────────────────────── Top-level report ──────────────────────────────


class MRDiff(BaseModel):
    """Input to the pipeline: the changed surface of a merge request."""

    mr_ref: str = "demo"
    changed_files: list[str] = Field(default_factory=list)
    changed_symbols: list[str] = Field(default_factory=list)
    title: str = ""


class Scenario(BaseModel):
    """A curated demo merge request shown in the dashboard's scenario selector."""

    id: str
    title: str
    tag: str
    subtitle: str
    narrative: str
    changed_files: list[str] = Field(default_factory=list)
    changed_symbols: list[str] = Field(default_factory=list)


class BlastReport(BaseModel):
    """The full pipeline output."""

    mr_ref: str
    blast: BlastRadius
    history: HistoryResult
    risk: RiskScore
    decomposition: Decomposition
    mitigation: MitigationPlan
    carbon: CarbonEstimate
    review: ReviewDecision

// TypeScript mirror of the backend pydantic models (agents/models.py).

export type NodeKind = "file" | "function" | "service" | "pipeline" | "module";
export type EdgeKind = "calls" | "imports" | "depends_on" | "triggers" | "owns";

export interface GraphNode {
  id: string;
  label: string;
  kind: NodeKind;
  path?: string | null;
  owners: string[];
  team?: string | null;
  security_sensitive: boolean;
}

export interface GraphEdge {
  source: string;
  target: string;
  kind: EdgeKind;
}

export interface FullGraph {
  nodes: GraphNode[];
  edges: GraphEdge[];
  transport: string;
}

export interface BlastNode {
  id: string;
  label: string;
  kind: NodeKind;
  path?: string | null;
  distance: number;
  owners: string[];
  team?: string | null;
  security_sensitive: boolean;
  incident_propensity: number;
  incident_count: number;
}

export interface BlastRadius {
  ground_zero: string[];
  nodes: BlastNode[];
  edges: GraphEdge[];
  pipelines: string[];
  teams: string[];
  max_depth: number;
  transport: string;
}

export interface NodeHistory {
  node_id: string;
  incident_count: number;
  pipeline_failures: number;
  recent_mrs: number;
  last_incident_days_ago?: number | null;
  propensity: number;
  note: string;
}

export interface RiskFactor {
  name: string;
  raw: number;
  normalized: number;
  weight: number;
  contribution: number;
  detail: string;
}

export interface RiskScore {
  score: number;
  band: string;
  confidence: number;
  factors: RiskFactor[];
  reasoning: string;
}

export interface SplitProposal {
  label: string;
  files: string[];
  rationale: string;
  projected_blast_size: number;
  projected_risk: number;
}

export interface Decomposition {
  original_blast_size: number;
  original_risk: number;
  splits: SplitProposal[];
  projected_max_blast_size: number;
  reduction_pct: number;
  rationale: string;
}

export interface OwnerAsk {
  owner: string;
  team?: string | null;
  reason: string;
}

export interface MitigationPlan {
  owners_to_review: OwnerAsk[];
  tests_to_add: string[];
  deploy_sequence: string[];
  rollout_notes: string[];
}

export interface CarbonEstimate {
  pipelines: number;
  avg_job_minutes: number;
  gco2_per_minute: number;
  grams_co2: number;
  kg_co2: number;
  methodology: string;
}

export interface ReviewDecision {
  action: "comment" | "issue";
  confidence: number;
  threshold: number;
  markdown: string;
  title: string;
}

export interface Scenario {
  id: string;
  title: string;
  tag: string;
  subtitle: string;
  narrative: string;
  changed_files: string[];
  changed_symbols: string[];
}

export type SSEEvent =
  | { event: "flow_started"; data: { mr_ref: string; transport: string; changed_files: string[] } }
  | { event: "agent_started"; data: { agent: string; message: string } }
  | { event: "node_discovered"; data: { node: BlastNode } }
  | { event: "edge_traversed"; data: { edge: GraphEdge } }
  | { event: "blast_ready"; data: { blast: BlastRadius } }
  | { event: "history_flagged"; data: { node: NodeHistory } }
  | { event: "history_ready"; data: { history: { nodes: NodeHistory[] } } }
  | { event: "risk_scored"; data: { risk: RiskScore } }
  | { event: "decomposition_ready"; data: { decomposition: Decomposition } }
  | { event: "plan_ready"; data: { mitigation: MitigationPlan; carbon: CarbonEstimate } }
  | { event: "review_ready"; data: { review: ReviewDecision } }
  | { event: "done"; data: { report: unknown } };

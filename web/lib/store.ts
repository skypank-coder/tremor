"use client";

import { create } from "zustand";
import { analyzeStream, fetchGraph, fetchScenarios } from "./api";
import { blastLayout, idleLayout, splitLayout, type Vec3 } from "./layout3d";
import type {
  BlastRadius,
  CarbonEstimate,
  Decomposition,
  FullGraph,
  MitigationPlan,
  NodeHistory,
  RiskScore,
  ReviewDecision,
  Scenario,
  SSEEvent,
} from "./types";

export type Mode = "idle" | "analyzing" | "analyzed" | "split";
export type RightTab = "risk" | "split" | "blast" | "plan" | "comment";

interface AgentMsg {
  agent: string;
  message: string;
}

interface TremorState {
  graph: FullGraph | null;
  scenarios: Scenario[];
  activeScenario: string; // scenario id or "custom"
  mode: Mode;
  transport: string;
  mrRef: string;
  rightTab: RightTab;

  buildMode: boolean;
  selectedFiles: Set<string>;

  targets: Record<string, Vec3>;
  distances: Record<string, number>;
  discovered: Set<string>;
  shockwave: number;

  blast: BlastRadius | null;
  historyFlags: Record<string, NodeHistory>;
  risk: RiskScore | null;
  decomposition: Decomposition | null;
  mitigation: MitigationPlan | null;
  carbon: CarbonEstimate | null;
  review: ReviewDecision | null;

  clusterOf: Record<string, number>;
  clusterCount: number;

  agents: AgentMsg[];
  activeAgent: string | null;
  hovered: string | null;
  selected: string | null;
  toast: string | null;
  posted: boolean;
  abort: (() => void) | null;

  init: () => Promise<void>;
  setScenario: (id: string) => void;
  analyze: () => void;
  applySplit: () => void;
  reset: () => void;
  setHovered: (id: string | null) => void;
  setSelected: (id: string | null) => void;
  setRightTab: (t: RightTab) => void;
  toggleBuildMode: () => void;
  toggleFile: (id: string) => void;
  clearSelection: () => void;
  postToMR: () => void;
  setToast: (t: string | null) => void;
}

const ANALYSIS_RESET = {
  mode: "analyzing" as Mode,
  agents: [] as AgentMsg[],
  activeAgent: null,
  distances: {},
  discovered: new Set<string>(),
  shockwave: -1,
  blast: null,
  historyFlags: {},
  risk: null,
  decomposition: null,
  mitigation: null,
  carbon: null,
  review: null,
  clusterOf: {},
  clusterCount: 0,
  posted: false,
  rightTab: "risk" as RightTab,
};

export const useTremor = create<TremorState>((set, get) => ({
  graph: null,
  scenarios: [],
  activeScenario: "overbroad",
  mode: "idle",
  transport: "local",
  mrRef: "",
  rightTab: "risk",
  buildMode: false,
  selectedFiles: new Set(),
  targets: {},
  distances: {},
  discovered: new Set(),
  shockwave: -1,
  blast: null,
  historyFlags: {},
  risk: null,
  decomposition: null,
  mitigation: null,
  carbon: null,
  review: null,
  clusterOf: {},
  clusterCount: 0,
  agents: [],
  activeAgent: null,
  hovered: null,
  selected: null,
  toast: null,
  posted: false,
  abort: null,

  async init() {
    const [graph, scenarios] = await Promise.all([fetchGraph(), fetchScenarios()]);
    set({
      graph,
      scenarios,
      transport: graph.transport,
      targets: idleLayout(graph),
      activeScenario: scenarios[0]?.id ?? "overbroad",
    });
  },

  setScenario(id) {
    const { graph } = get();
    get().abort?.();
    set({
      ...ANALYSIS_RESET,
      activeScenario: id,
      buildMode: false,
      selectedFiles: new Set(),
      mode: "idle",
      targets: graph ? idleLayout(graph) : {},
    });
  },

  analyze() {
    const { graph, abort, activeScenario, buildMode, selectedFiles } = get();
    if (!graph) return;
    abort?.();
    set({ ...ANALYSIS_RESET, mode: "analyzing", targets: idleLayout(graph) });

    const body: Record<string, unknown> =
      buildMode && selectedFiles.size > 0
        ? { changed_files: Array.from(selectedFiles), mr_ref: "custom MR", pace: 0.1 }
        : { scenario: activeScenario, pace: 0.1 };

    const stop = analyzeStream(
      (ev: SSEEvent) => handleEvent(ev, set, get),
      (e) => set({ toast: "Analysis stream error — is the backend running?" , mode: "idle" }),
      body,
    );
    set({ abort: stop });
  },

  applySplit() {
    const { graph, decomposition, blast } = get();
    if (!graph || !decomposition || !blast || decomposition.splits.length === 0) return;
    const clusterOf: Record<string, number> = {};
    decomposition.splits.forEach((s, ci) => s.files.forEach((f) => (clusterOf[f] = ci)));
    const seedCluster = { ...clusterOf };
    for (const n of blast.nodes) {
      if (clusterOf[n.id] !== undefined) continue;
      clusterOf[n.id] = pickCluster(n.id, seedCluster);
    }
    set({
      mode: "split",
      clusterOf,
      clusterCount: decomposition.splits.length,
      targets: splitLayout(graph, clusterOf, decomposition.splits.length),
      toast: `Safer split applied — worst-case blast ${decomposition.original_blast_size} → ${decomposition.projected_max_blast_size}`,
    });
    setTimeout(() => set({ toast: null }), 2600);
  },

  reset() {
    const { graph, abort } = get();
    abort?.();
    set({ ...ANALYSIS_RESET, mode: "idle", targets: graph ? idleLayout(graph) : {}, selected: null });
  },

  setHovered: (id) => set({ hovered: id }),
  setSelected: (id) => set({ selected: id }),
  setRightTab: (t) => set({ rightTab: t }),

  toggleBuildMode() {
    const { buildMode, graph } = get();
    get().abort?.();
    set({
      ...ANALYSIS_RESET,
      buildMode: !buildMode,
      selectedFiles: new Set(),
      mode: "idle",
      targets: graph ? idleLayout(graph) : {},
    });
  },

  toggleFile(id) {
    const sel = new Set(get().selectedFiles);
    if (sel.has(id)) sel.delete(id);
    else sel.add(id);
    set({ selectedFiles: sel });
  },

  clearSelection: () => set({ selectedFiles: new Set() }),

  postToMR() {
    const { review } = get();
    const where = review?.action === "issue" ? "filed as an issue" : "posted to the MR";
    set({ posted: true, toast: `Tremor report ${where} ✓` });
    setTimeout(() => set({ toast: null }), 2600);
  },

  setToast: (t) => set({ toast: t }),
}));

function pickCluster(id: string, seedCluster: Record<string, number>): number {
  let best = 0;
  let bestScore = -1;
  for (const [seed, ci] of Object.entries(seedCluster)) {
    const score = sharedPrefix(id, seed);
    if (score > bestScore) {
      bestScore = score;
      best = ci;
    }
  }
  return best;
}

function sharedPrefix(a: string, b: string): number {
  const pa = a.split("/");
  const pb = b.split("/");
  let i = 0;
  while (i < pa.length && i < pb.length && pa[i] === pb[i]) i++;
  return i;
}

function handleEvent(
  ev: SSEEvent,
  set: (partial: Partial<TremorState>) => void,
  get: () => TremorState,
) {
  switch (ev.event) {
    case "flow_started":
      set({ mrRef: ev.data.mr_ref, transport: ev.data.transport });
      break;
    case "agent_started": {
      const agents = [...get().agents, { agent: ev.data.agent, message: ev.data.message }];
      set({ agents, activeAgent: ev.data.agent });
      break;
    }
    case "node_discovered": {
      const n = ev.data.node;
      const distances = { ...get().distances, [n.id]: n.distance };
      const discovered = new Set(get().discovered);
      discovered.add(n.id);
      set({ distances, discovered, shockwave: Math.max(get().shockwave, n.distance) });
      break;
    }
    case "blast_ready": {
      const blast = ev.data.blast;
      const graph = get().graph!;
      const distances: Record<string, number> = {};
      blast.nodes.forEach((n) => (distances[n.id] = n.distance));
      set({ blast, distances, targets: blastLayout(graph, distances) });
      break;
    }
    case "history_flagged": {
      const n = ev.data.node;
      set({ historyFlags: { ...get().historyFlags, [n.node_id]: n } });
      break;
    }
    case "history_ready": {
      const flags = { ...get().historyFlags };
      ev.data.history.nodes.forEach((n) => {
        if (n.propensity >= 0.4) flags[n.node_id] = n;
      });
      set({ historyFlags: flags });
      break;
    }
    case "risk_scored":
      set({ risk: ev.data.risk });
      break;
    case "decomposition_ready":
      set({ decomposition: ev.data.decomposition });
      break;
    case "plan_ready":
      set({ mitigation: ev.data.mitigation, carbon: ev.data.carbon });
      break;
    case "review_ready":
      set({ review: ev.data.review });
      break;
    case "done": {
      const d = get().decomposition;
      const beneficial = !!d && d.projected_max_blast_size < d.original_blast_size;
      // Surface the headline feature: jump to the Split tab when a split helps.
      set({
        mode: "analyzed",
        activeAgent: null,
        shockwave: -1,
        rightTab: beneficial ? "split" : "risk",
      });
      break;
    }
  }
}

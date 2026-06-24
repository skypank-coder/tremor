"use client";

import { useTremor } from "../lib/store";
import { orderedTeams } from "../lib/teams";

const AGENT_ORDER = [
  "cartographer",
  "historian",
  "risk_scorer",
  "decomposer",
  "mitigation_planner",
  "reviewer",
];

const AGENT_LABEL: Record<string, string> = {
  cartographer: "Cartographer",
  historian: "Historian",
  risk_scorer: "Risk Scorer",
  decomposer: "Decomposer",
  mitigation_planner: "Mitigation Planner",
  reviewer: "Reviewer",
};

const AGENT_ROLE: Record<string, string> = {
  cartographer: "Maps blast radius from Orbit",
  historian: "Predicts risk from graph history",
  risk_scorer: "Scores 0–100 with reasoning",
  decomposer: "Proposes a safer MR split",
  mitigation_planner: "Owners · tests · rollout",
  reviewer: "Routes: comment vs. issue",
};

export default function LeftPanel() {
  const scenarios = useTremor((s) => s.scenarios);
  const active = useTremor((s) => s.activeScenario);
  const buildMode = useTremor((s) => s.buildMode);
  const selectedFiles = useTremor((s) => s.selectedFiles);
  const mrRef = useTremor((s) => s.mrRef);
  const agents = useTremor((s) => s.agents);
  const activeAgent = useTremor((s) => s.activeAgent);

  const scenario = scenarios.find((s) => s.id === active);
  const seen = new Set(agents.map((a) => a.agent));
  const msgOf: Record<string, string> = {};
  agents.forEach((a) => (msgOf[a.agent] = a.message));

  return (
    <aside className="sidebar left">
      <div className="panel mr-card">
        <div className="label">Merge request</div>
        {buildMode ? (
          <>
            <div className="mr-title">Custom MR</div>
            <div className="mono mr-ref">
              {selectedFiles.size > 0
                ? Array.from(selectedFiles).join(", ")
                : "select file nodes in the graph…"}
            </div>
          </>
        ) : (
          <>
            <div className="mr-title">{scenario?.title ?? "—"}</div>
            <div className="mono mr-ref">{mrRef || scenario?.subtitle}</div>
            <p className="narrative">{scenario?.narrative}</p>
          </>
        )}
      </div>

      <div className="panel">
        <div className="label">Agent flow</div>
        <div className="timeline">
          {AGENT_ORDER.map((a, i) => {
            const isActive = activeAgent === a;
            const isDone = seen.has(a) && !isActive;
            return (
              <div key={a} className={`agent-row ${isActive ? "active" : ""} ${isDone ? "done" : ""}`}>
                <div className="agent-rail">
                  <span className="agent-ico">{isDone ? "✓" : i + 1}</span>
                  {i < AGENT_ORDER.length - 1 && <span className="agent-line" />}
                </div>
                <div className="agent-body">
                  <div className="agent-name">{AGENT_LABEL[a]}</div>
                  <div className="agent-msg">{msgOf[a] || AGENT_ROLE[a]}</div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="panel legend">
        <div className="label">Teams</div>
        <div className="legend-grid">
          {orderedTeams().map(([team, color]) => (
            <span key={team}>
              <i style={{ background: color }} /> {team}
            </span>
          ))}
          <span><i style={{ background: "#5eead4" }} /> pipeline</span>
        </div>
        <div className="label" style={{ marginTop: 12 }}>
          Blast
        </div>
        <div className="legend-grid">
          <span><i style={{ background: "#ffffff" }} /> ground zero</span>
          <span><i style={{ background: "#22d3ee" }} /> ring 1</span>
          <span><i style={{ background: "#7c3aed" }} /> ring 2</span>
          <span><i style={{ background: "#ec4899" }} /> ring 3+</span>
          <span><i style={{ background: "#fb923c" }} /> history flag</span>
        </div>
      </div>
    </aside>
  );
}

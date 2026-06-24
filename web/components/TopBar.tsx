"use client";

import { useTremor } from "../lib/store";
import { isLiveTransport, transportLabel } from "../lib/transport";

export default function TopBar() {
  const scenarios = useTremor((s) => s.scenarios);
  const active = useTremor((s) => s.activeScenario);
  const setScenario = useTremor((s) => s.setScenario);
  const analyze = useTremor((s) => s.analyze);
  const reset = useTremor((s) => s.reset);
  const mode = useTremor((s) => s.mode);
  const transport = useTremor((s) => s.transport);
  const buildMode = useTremor((s) => s.buildMode);
  const toggleBuildMode = useTremor((s) => s.toggleBuildMode);
  const selectedFiles = useTremor((s) => s.selectedFiles);

  const canAnalyze = mode !== "analyzing" && (!buildMode || selectedFiles.size > 0);

  return (
    <header className="topbar">
      <div className="brand">
        <span className="tremor-dot" />
        <div>
          <h1>Tremor</h1>
          <p className="tagline">Predictive blast-radius intelligence for GitLab Orbit</p>
        </div>
      </div>

      <div className="scenario-bar">
        {!buildMode ? (
          <div className="segmented" role="tablist" aria-label="Scenario">
            {scenarios.map((s) => (
              <button
                key={s.id}
                role="tab"
                aria-selected={active === s.id}
                className={`seg ${active === s.id ? "on" : ""}`}
                onClick={() => setScenario(s.id)}
                title={s.subtitle}
              >
                <span className="seg-title">{s.title}</span>
                <span className="seg-tag">{s.tag}</span>
              </button>
            ))}
          </div>
        ) : (
          <div className="build-hint">
            <span className="chip on">Build mode</span>
            <span className="muted">
              Click <b>file</b> nodes in the graph to compose an MR
              {selectedFiles.size > 0 ? ` · ${selectedFiles.size} selected` : ""}
            </span>
          </div>
        )}
      </div>

      <div className="top-actions">
        <span
          className={`chip ${isLiveTransport(transport) ? "on" : ""}`}
          title={`GitLab Orbit transport: ${transport}`}
        >
          <span className="dot" /> GitLab Orbit · {transportLabel(transport)}
        </span>
        <button
          className={`btn ghost small ${buildMode ? "on" : ""}`}
          onClick={toggleBuildMode}
          title="Compose a custom MR by selecting files"
        >
          {buildMode ? "✕ Exit build" : "+ Build MR"}
        </button>
        {mode !== "idle" && (
          <button className="btn ghost small" onClick={reset}>
            Reset
          </button>
        )}
        <button className="btn detonate" onClick={analyze} disabled={!canAnalyze}>
          {mode === "analyzing" ? "Detonating…" : "⚡ Detonate"}
        </button>
      </div>
    </header>
  );
}

"use client";

import { AnimatePresence } from "framer-motion";
import dynamic from "next/dynamic";
import IntroHero from "./IntroHero";
import LeftPanel from "./LeftPanel";
import RightPanel from "./RightPanel";
import TopBar from "./TopBar";
import { useTremor } from "../lib/store";
import { transportLabel } from "../lib/transport";

const Graph3D = dynamic(() => import("./Graph3D"), { ssr: false });

export default function DemoSection() {
  const graph = useTremor((s) => s.graph);
  const carbon = useTremor((s) => s.carbon);
  const transport = useTremor((s) => s.transport);
  const mode = useTremor((s) => s.mode);
  const hovered = useTremor((s) => s.hovered);
  const risk = useTremor((s) => s.risk);
  const buildMode = useTremor((s) => s.buildMode);

  const hoverNode = graph?.nodes.find((n) => n.id === hovered);
  const showIntro = mode === "idle" && !risk && !buildMode;

  return (
    <div className="demo-shell">
      <TopBar />
      <div className="body">
        <LeftPanel />

        <div className="canvas-wrap">
          <div className="overlay-hud">
            <span className="chip">
              <span className="dot" /> {graph ? `${graph.nodes.length} nodes` : "loading…"}
            </span>
            <span className="chip" title={`Orbit transport: ${transport}`}>
              Orbit · {transportLabel(transport)}
            </span>
            <span className="chip">
              {mode === "idle"
                ? "ready"
                : mode === "analyzing"
                ? "propagating shockwave…"
                : mode === "split"
                ? "safer split applied"
                : "analysis complete"}
            </span>
          </div>

          {graph ? <Graph3D /> : null}

          <AnimatePresence>{showIntro && <IntroHero />}</AnimatePresence>

          {hoverNode && (
            <div className="tooltip">
              <div className="mono tt-path">{hoverNode.path ?? hoverNode.id}</div>
              <div className="muted">
                {hoverNode.kind}
                {hoverNode.team ? ` · ${hoverNode.team}` : ""}
                {hoverNode.security_sensitive ? " · 🔒 security" : ""}
              </div>
              {hoverNode.owners.length > 0 && (
                <div className="muted">owners: {hoverNode.owners.join(", ")}</div>
              )}
            </div>
          )}

          {carbon && mode !== "idle" && (
            <div className="carbon-ribbon panel">
              🌱 {carbon.pipelines} pipeline(s) ≈ {carbon.kg_co2.toFixed(2)} kg CO₂ of CI re-runs —
              caught pre-merge.
            </div>
          )}
        </div>

        <RightPanel />
      </div>
    </div>
  );
}

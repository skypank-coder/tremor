"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useTremor } from "../lib/store";
import MRComment from "./MRComment";
import RiskGauge from "./RiskGauge";
import type { RightTab } from "../lib/store";

const FACTOR_LABEL: Record<string, string> = {
  downstream_callers: "Downstream callers",
  fanout_depth: "Fan-out depth",
  security_paths: "Security paths",
  teams_impacted: "Teams impacted",
  pipeline_fanout: "Pipeline fan-out",
  incident_propensity: "Incident propensity",
};

const TABS: { id: RightTab; label: string }[] = [
  { id: "risk", label: "Risk" },
  { id: "split", label: "Split" },
  { id: "blast", label: "Blast" },
  { id: "plan", label: "Plan" },
  { id: "comment", label: "Comment" },
];

export default function RightPanel() {
  const tab = useTremor((s) => s.rightTab);
  const setTab = useTremor((s) => s.setRightTab);
  const risk = useTremor((s) => s.risk);
  const decomposition = useTremor((s) => s.decomposition);
  const blast = useTremor((s) => s.blast);
  const historyFlags = useTremor((s) => s.historyFlags);
  const mitigation = useTremor((s) => s.mitigation);
  const carbon = useTremor((s) => s.carbon);
  const mode = useTremor((s) => s.mode);
  const applySplit = useTremor((s) => s.applySplit);
  const reset = useTremor((s) => s.reset);
  const setHovered = useTremor((s) => s.setHovered);
  const hovered = useTremor((s) => s.hovered);

  const ready = !!risk;

  return (
    <aside className="sidebar right">
      <div className="tabs">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`tab ${tab === t.id ? "on" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <div className="tab-body scrolly">
        {!ready && <div className="muted empty-tab">Detonate to populate this panel.</div>}

        {/* RISK */}
        {ready && tab === "risk" && risk && (
          <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
            <RiskGauge risk={risk} />
            <p className="muted reasoning">{risk.reasoning}</p>
            {risk.factors
              .slice()
              .sort((a, b) => b.contribution - a.contribution)
              .map((f, i) => (
                <motion.div
                  className="factor"
                  key={f.name}
                  initial={{ opacity: 0, x: 10 }}
                  animate={{ opacity: 1, x: 0 }}
                  transition={{ delay: 0.1 + i * 0.06 }}
                >
                  <div className="factor-head">
                    <span>{FACTOR_LABEL[f.name] ?? f.name}</span>
                    <span className="mono">+{f.contribution.toFixed(1)}</span>
                  </div>
                  <div className="bar">
                    <motion.span
                      initial={{ width: 0 }}
                      animate={{ width: `${Math.min(100, f.normalized * 100)}%` }}
                      transition={{ delay: 0.15 + i * 0.06, duration: 0.5 }}
                    />
                  </div>
                  <div className="factor-detail muted">{f.detail}</div>
                </motion.div>
              ))}
          </motion.div>
        )}

        {/* SPLIT */}
        {ready && tab === "split" && decomposition && (
          <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }}>
            <p className="muted reasoning">{decomposition.rationale}</p>
            {decomposition.projected_max_blast_size < decomposition.original_blast_size && (
              <div className="bignum">
                <span className="from">{decomposition.original_blast_size}</span>
                <span>→</span>
                <span className="to">{decomposition.projected_max_blast_size}</span>
                <span className="pct">−{decomposition.reduction_pct.toFixed(0)}%</span>
                <span className="muted">worst-case blast</span>
              </div>
            )}
            {decomposition.splits.length === 0 ? (
              <div className="callout">
                No beneficial split — these files are tightly coupled (or it's a single
                change). Shipping as one reviewed MR is the right call.
              </div>
            ) : (
              <>
                {decomposition.splits.map((s, i) => (
                  <div className={`split-card c${i % 3}`} key={s.label}>
                    <div className="lab">{s.label}</div>
                    <div className="muted">
                      blast {s.projected_blast_size} · risk {s.projected_risk}
                    </div>
                    <div className="files mono">{s.files.join(", ")}</div>
                  </div>
                ))}
                {mode !== "split" ? (
                  <button
                    className="btn"
                    onClick={applySplit}
                    disabled={decomposition.reduction_pct <= 0}
                  >
                    ✂ Apply safer split
                  </button>
                ) : (
                  <button className="btn ghost" onClick={reset}>
                    ↺ Restore single MR
                  </button>
                )}
              </>
            )}
          </motion.div>
        )}

        {/* BLAST */}
        {ready && tab === "blast" && blast && (
          <div>
            <div className="muted" style={{ marginBottom: 8 }}>
              {blast.nodes.length} nodes · {blast.teams.length} teams · {blast.pipelines.length}{" "}
              pipelines · depth {blast.max_depth}
            </div>
            {blast.nodes.length === 0 ? (
              <div className="callout">No verified blast radius — see the Comment tab.</div>
            ) : (
              <table className="blast">
                <thead>
                  <tr>
                    <th>Node</th>
                    <th>Dist</th>
                    <th>Team</th>
                  </tr>
                </thead>
                <tbody>
                  {blast.nodes
                    .slice()
                    .sort((a, b) => a.distance - b.distance)
                    .map((n) => (
                      <tr
                        key={n.id}
                        className={historyFlags[n.id] ? "flagged" : ""}
                        onMouseEnter={() => setHovered(n.id)}
                        onMouseLeave={() => setHovered(null)}
                        style={{
                          outline: hovered === n.id ? "1px solid rgba(34,211,238,0.5)" : "none",
                        }}
                      >
                        <td className="mono">{n.label}</td>
                        <td>{n.distance}</td>
                        <td className="muted">{n.team ?? "—"}</td>
                      </tr>
                    ))}
                </tbody>
              </table>
            )}
          </div>
        )}

        {/* PLAN */}
        {ready && tab === "plan" && mitigation && (
          <div>
            <div className="label">Request review from</div>
            {mitigation.owners_to_review.map((o) => (
              <div key={o.owner} className="owner">
                <span className="mono">{o.owner}</span>
                <div className="muted">{o.reason}</div>
              </div>
            ))}
            <div className="label" style={{ marginTop: 12 }}>
              Tests to add
            </div>
            <ul className="plan-list">
              {mitigation.tests_to_add.map((t, i) => (
                <li key={i}>{t}</li>
              ))}
            </ul>
            <div className="label" style={{ marginTop: 12 }}>
              Deploy sequence
            </div>
            <ol className="plan-list">
              {mitigation.deploy_sequence.map((d, i) => (
                <li key={i} className="muted">
                  {d}
                </li>
              ))}
            </ol>
            {carbon && (
              <div className="callout green" style={{ marginTop: 12 }}>
                🌱 ~{carbon.kg_co2.toFixed(2)} kg CO₂ of CI re-runs across {carbon.pipelines}{" "}
                pipeline(s) — caught pre-merge.
              </div>
            )}
          </div>
        )}

        {/* COMMENT */}
        {ready && tab === "comment" && <MRComment />}
      </div>
    </aside>
  );
}

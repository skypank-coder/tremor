"use client";

import { motion } from "framer-motion";
import Logo from "./Logo";

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-80px" },
  transition: { duration: 0.5 },
};

function scrollToDemo() {
  document.getElementById("demo")?.scrollIntoView({ behavior: "smooth" });
}

export function Nav() {
  return (
    <nav className="nav">
      <div className="nav-brand">
        <Logo size={30} />
        <span>Tremor</span>
      </div>
      <div className="nav-links">
        <a href="#problem">Problem</a>
        <a href="#how">How it works</a>
        <a href="#demo">Demo</a>
        <a href="#solution">Solution</a>
        <a href="#stack">Stack</a>
      </div>
      <button className="btn small detonate" onClick={scrollToDemo}>
        Launch demo ↓
      </button>
    </nav>
  );
}

export function Hero() {
  return (
    <header className="hero">
      <div className="hero-glow" />
      <motion.div className="hero-inner" {...fadeUp}>
        <div className="hero-badges">
          <span className="chip">GitLab Transcend · Showcase</span>
          <span className="chip">MIT</span>
          <span className="chip">119 tests</span>
          <span className="chip">runs offline</span>
        </div>
        <div className="hero-logo">
          <Logo size={76} />
        </div>
        <h1 className="hero-title">
          Know what a merge request will <span className="grad">break</span>
          <br />— before you merge it.
        </h1>
        <p className="hero-sub">
          Tremor reads <b>GitLab Orbit&apos;s</b> lifecycle graph the instant an MR opens: it
          maps the change&apos;s <b>blast radius</b>, predicts incident risk from history, and
          proposes a <b>safer split</b> that shrinks the blast.
        </p>
        <div className="hero-cta">
          <button className="btn detonate big" onClick={scrollToDemo}>
            ⚡ Watch it detonate
          </button>
          <a className="btn ghost big" href="#how">
            How it works
          </a>
        </div>
        <div className="hero-tagline mono">predictive blast-radius intelligence for gitlab orbit</div>
      </motion.div>
    </header>
  );
}

const PAINS = [
  {
    icon: "👁️",
    title: "Invisible reach",
    body: "A three-line change can cascade across services, pipelines, and teams no reviewer can see in a diff.",
  },
  {
    icon: "🧠",
    title: "No memory",
    body: "Review ignores that the touched file caused three incidents last quarter. The graph remembers; humans don't.",
  },
  {
    icon: "📦",
    title: "All-or-nothing MRs",
    body: "A risky change ships bundled with trivial edits, so the whole MR inherits the risk — and the whole thing waits.",
  },
];

export function Problem() {
  return (
    <section id="problem" className="section">
      <motion.div {...fadeUp} className="section-head">
        <div className="kicker">The problem</div>
        <h2>A diff shows you lines. It doesn&apos;t show you blast radius.</h2>
        <p className="lede">
          Pre-merge, the most important question is the hardest to answer: <i>what does this
          actually touch, and how badly could it go wrong?</i>
        </p>
      </motion.div>
      <div className="cards-3">
        {PAINS.map((p, i) => (
          <motion.div key={p.title} className="card pain" {...fadeUp} transition={{ duration: 0.5, delay: i * 0.08 }}>
            <div className="card-ico">{p.icon}</div>
            <h3>{p.title}</h3>
            <p>{p.body}</p>
          </motion.div>
        ))}
      </div>
    </section>
  );
}

const AGENTS = [
  {
    n: "01",
    name: "Cartographer",
    role: "Maps the blast radius from Orbit",
    detail:
      "Calls get_graph_schema once, then query_graph with Orbit's structured traversal DSL (not Cypher) to pull direct callers, transitive dependents, triggered pipelines and CODEOWNERS.",
    io: "MR diff → typed BlastRadius graph",
    accent: "#22d3ee",
  },
  {
    n: "02",
    name: "Historian",
    role: "Predicts risk from graph history",
    detail:
      "Reads Orbit's lifecycle history — prior incidents, pipeline failures and MRs on the affected nodes — and forecasts a per-node incident propensity.",
    io: "blast nodes → incident-propensity signal",
    accent: "#fb923c",
    badge: "new capability",
  },
  {
    n: "03",
    name: "Risk Scorer",
    role: "Scores 0–100 with reasoning",
    detail:
      "Blends blast geometry, teams & pipelines impacted, security exposure and historical propensity into an explainable score with a per-factor breakdown.",
    io: "blast + history → score + factors",
    accent: "#a78bfa",
  },
  {
    n: "04",
    name: "Decomposer",
    role: "Proposes a safer MR split",
    detail:
      "Reasons over the graph to split the change into 2–3 MRs that isolate the high-risk subgraph and shrink the worst-case blast — and proves the new, smaller radius.",
    io: "change → split plan (−blast %)",
    accent: "#ec4899",
    badge: "new capability",
  },
  {
    n: "05",
    name: "Mitigation Planner",
    role: "Owners · tests · rollout",
    detail:
      "Turns the graph into actions: the exact cross-repo owners to tag (with reasons), tests to add, and a staged deploy order derived from blast distance.",
    io: "blast → concrete checklist",
    accent: "#34d399",
  },
  {
    n: "06",
    name: "Reviewer",
    role: "Router / guard",
    detail:
      "High confidence → posts the report as an MR comment. Low confidence → files an issue for human review. Never posts an unverified blast map as authoritative.",
    io: "report → comment | issue",
    accent: "#f59e0b",
  },
];

export function HowItWorks() {
  return (
    <section id="how" className="section">
      <motion.div {...fadeUp} className="section-head">
        <div className="kicker">How it works</div>
        <h2>Six agents, one Duo flow, driven by Orbit.</h2>
        <p className="lede">
          A real GitLab Duo Agent Platform flow. Each agent streams its progress over SSE, so
          the 3D graph animates in lockstep with the analysis.
        </p>
      </motion.div>
      <div className="cards-agents">
        {AGENTS.map((a, i) => (
          <motion.div
            key={a.name}
            className="card agent-card"
            {...fadeUp}
            transition={{ duration: 0.45, delay: (i % 3) * 0.07 }}
            style={{ "--accent": a.accent } as React.CSSProperties}
          >
            <div className="agent-card-top">
              <span className="agent-num">{a.n}</span>
              {a.badge && <span className="agent-badge">{a.badge}</span>}
            </div>
            <h3>{a.name}</h3>
            <div className="agent-role">{a.role}</div>
            <p>{a.detail}</p>
            <div className="agent-io mono">{a.io}</div>
          </motion.div>
        ))}
      </div>

      <motion.div {...fadeUp} className="transports">
        <div className="kicker">Meaningful Orbit use</div>
        <p>
          One adapter, five interchangeable transports selected by <code>ORBIT_TRANSPORT</code>:
        </p>
        <div className="transport-row">
          <span className="chip">MCP · query_graph / get_graph_schema</span>
          <span className="chip">REST · /api/v4/orbit/query</span>
          <span className="chip">CLI · glab orbit remote query</span>
          <span className="chip on">glab · orbit local index + sql</span>
          <span className="chip">local · offline fixtures</span>
        </div>
        <pre className="codeblock">
{`{"query": {"query_type": "traversal",
           "node": {"id": "d", "entity": "Definition",
                    "columns": ["id", "name", "path", "kind"],
                    "filters": {"path": {"op": "starts_with",
                                         "value": "group/proj/"}}},
           "limit": 500},
 "format": "raw"}`}
        </pre>
      </motion.div>
    </section>
  );
}

export function DemoHeader() {
  return (
    <motion.div {...fadeUp} className="section-head demo-head">
      <div className="kicker">See it live</div>
      <h2>Pick a scenario. Detonate. Apply the safer split.</h2>
      <p className="lede">
        Everything below runs on real Orbit data (offline path) — the shockwave propagates
        along the actual edges, and the graph re-arranges when you apply the split.
      </p>
    </motion.div>
  );
}

export function Solution() {
  return (
    <section id="solution" className="section">
      <motion.div {...fadeUp} className="section-head">
        <div className="kicker">Beyond blast radius</div>
        <h2>Two capabilities Orbit doesn&apos;t showcase.</h2>
        <p className="lede">
          Plain blast radius is the obvious demo. Tremor turns the graph from a map into a
          forecast — and a planning surface.
        </p>
      </motion.div>
      <div className="cards-2">
        <motion.div className="card feature" {...fadeUp}>
          <div className="feature-num">01</div>
          <h3>Predictive history</h3>
          <p>
            The Historian reads the graph&apos;s past — incidents, pipeline failures, prior MRs —
            and forecasts which nodes are most likely to break. The static map becomes a
            forward-looking risk signal.
          </p>
        </motion.div>
        <motion.div className="card feature" {...fadeUp} transition={{ duration: 0.5, delay: 0.08 }}>
          <div className="feature-num">02</div>
          <h3>Counterfactual decomposition</h3>
          <p>
            The Decomposer proposes splitting an over-broad MR so the high-risk subgraph ships
            alone — dropping the worst-case blast <b className="grad">10 → 4 (−60%)</b> in the
            demo. The graph re-arranges to prove it.
          </p>
        </motion.div>
      </div>
      <motion.div {...fadeUp} className="impact-ribbon">
        🌱 Every over-broad MR caught pre-merge also avoids needless CI re-runs — Tremor
        estimates the carbon footprint it saves, with an honest, configurable methodology.
      </motion.div>
    </section>
  );
}

export function Stack() {
  return (
    <section id="stack" className="section">
      <motion.div {...fadeUp} className="section-head">
        <div className="kicker">Built with</div>
        <h2>Typed, tested, and reproducible.</h2>
      </motion.div>
      <div className="cards-3">
        <motion.div className="card" {...fadeUp}>
          <h3>Backend</h3>
          <p className="muted">
            Python · FastAPI · pydantic · SSE streaming · DuckDB. Six agents behind a model-agnostic
            LLM client that degrades to deterministic heuristics — zero keys required.
          </p>
        </motion.div>
        <motion.div className="card" {...fadeUp} transition={{ duration: 0.5, delay: 0.08 }}>
          <h3>Frontend</h3>
          <p className="muted">
            Next.js · React Three Fiber · drei · postprocessing (bloom) · Framer Motion · Zustand.
            The 3D graph is driven live by the agent SSE stream.
          </p>
        </motion.div>
        <motion.div className="card" {...fadeUp} transition={{ duration: 0.5, delay: 0.16 }}>
          <h3>Orbit + Skill</h3>
          <p className="muted">
            MCP / REST / CLI / glab-local / fixture transports. Ships as a Duo Agent Platform skill
            with an MR-open auto-trigger, importable via the GitLab AI Catalog.
          </p>
        </motion.div>
      </div>
      <motion.div {...fadeUp} className="install">
        <pre className="codeblock">
{`make install      # backend (+ web), copies .env
make demo         # FastAPI :8000 + dashboard :3000
make orbit-check T=glab   # prove live Orbit (no account)`}
        </pre>
      </motion.div>
    </section>
  );
}

export function Footer() {
  return (
    <footer className="footer">
      <div className="footer-brand">
        <Logo size={26} />
        <span>Tremor</span>
      </div>
      <p className="muted">
        Predictive blast-radius intelligence for GitLab Orbit · MIT · built for the GitLab
        Transcend Hackathon.
      </p>
    </footer>
  );
}

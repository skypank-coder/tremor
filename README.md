# 🌐 Tremor

**Predictive blast-radius intelligence for GitLab Orbit.**

> The instant a merge request opens, Tremor queries **GitLab Orbit** — the lifecycle
> knowledge graph — to compute the change's full **blast radius**. Then it goes beyond a
> static map: it **predicts incident risk** from the graph's history and **proposes a
> safer way to split the MR** so the blast radius shrinks. All of it renders in a
> cinematic 3D dependency graph where the changed node detonates, a shockwave propagates
> along the real edges Orbit returns, and the graph visibly **re-arranges** when the
> safer split is applied.

<sub>**MIT** licensed ([LICENSE](LICENSE)) · **119 passing tests** · runs **fully offline** with zero credentials (`make demo`) · GitLab Duo Agent Platform flow</sub>

### 🔗 Links
- 🎬 **Demo video (≤3 min):** https://youtu.be/9LkpuaUnLyo
- 🤖 **AI Catalog agent:** https://gitlab.com/explore/ai-catalog/agents/1012041
- 📦 **Project (open source · MIT):** https://gitlab.com/gitlab-ai-hackathon/transcend/39301572
- 🏆 Built for the **GitLab Transcend Hackathon** — Showcase Track

> ⚡ **See it move:** the demo video shows the detonation + safer-split re-arrange end to
> end. Run it yourself in 30 seconds with `make demo` (zero credentials) — see
> [QUICKSTART.md](QUICKSTART.md).

---

## The pain

A diff shows you **lines**. It never shows you **blast radius**. Before merging, the
questions that actually decide whether a change is safe are the hardest to answer:

- What does this change *reach* — which services, pipelines, and teams downstream?
- Who actually needs to review it?
- Has this code been fragile before?
- Could we ship it more safely by splitting it?

So reviewers approve blind, over-broad MRs bundle a risky change with trivial edits
(making the whole thing risky), and incidents the history *predicted* slip through. The
context exists — it's in the graph — but nobody queries it at review time.

**Tremor turns Orbit's graph into a pre-merge decision: how big is the blast, how risky
is it, and can we ship it more safely?**

---

## Judging-axis evidence map

Everything a judge needs, organized by the four equally-weighted criteria.

### 🛠 Technological Implementation
- **Genuinely uses Orbit through five interchangeable transports** — one adapter
  ([`agents/orbit_adapter.py`](agents/orbit_adapter.py), select with `ORBIT_TRANSPORT`),
  all speaking Orbit's **real** wire format ([`agents/orbit_query.py`](agents/orbit_query.py)):
  - **REST** — `POST /api/v4/orbit/query`, `Authorization: Bearer`, traversal DSL
  - **CLI (remote)** — `glab orbit remote query -` / `glab orbit remote schema`
  - **glab (local)** — `glab orbit local index` + `glab orbit local sql` over the DuckDB
    graph (`gl_definition` / `gl_edge`) — **real Orbit, no GitLab account**
  - **MCP** — Orbit tools `query_graph` / `get_graph_schema` (Duo Agent Platform)
  - **local** — bundled fixtures for a zero-credential offline demo
- **The actual Orbit request** — a structured traversal DSL (not Cypher):

  ```json
  {"query": {"query_type": "traversal",
             "node": {"id": "d", "entity": "Definition",
                      "columns": ["id", "name", "path", "kind"],
                      "filters": {"path": {"op": "starts_with", "value": "group/proj/"}}},
             "limit": 500},
   "format": "raw"}
  ```

- **Prove it live in one command** — `make orbit-check T=glab` (or `rest`/`cli`) runs
  schema → graph → history through the chosen transport and prints exactly what Orbit
  returned ([`scripts/verify_orbit.py`](scripts/verify_orbit.py)).

- **A real Duo flow** — six cooperating agents behind a router/guard, streaming progress
  over SSE so the UI animates in lockstep:

  ```
  Cartographer ─▶ Historian ─▶ Risk Scorer ─▶ Decomposer ─▶ Mitigation Planner ─▶ Reviewer
   (Orbit map)   (history/      (0–100 +       (safer MR      (owners, tests,      (router/guard:
                  prediction)    reasoning)     split)         rollout)            comment | issue)
  ```

- **Typed end to end** (pydantic models in [`agents/models.py`](agents/models.py)) with
  **119 tests** covering every agent, all five transports (mocked network), risk
  determinism, reviewer routing, SSE event ordering, and a property that decomposition
  *genuinely* reduces blast. CI: [`.gitlab-ci.yml`](.gitlab-ci.yml).
- **It works:** `make demo` boots backend + dashboard with zero cloud credentials.

### 🎨 Design & Usability
- **Interact with it** — a 60fps "Deep-Space Orbital" 3D console (Next.js + React Three
  Fiber, bloom post-processing, starfield): detonation, ring-by-ring shockwave, pulsing
  history flags, a radial risk gauge that counts up, and the re-arrange money-shot.
  Respects `prefers-reduced-motion`.
- **Four real scenarios, one click each** — a segmented selector switches between an
  over-broad MR that splits **−60%**, a tightly-coupled refactor that *honestly can't* be
  split, a routine moderate change, and a sparse change the guard routes to a human. The
  full behaviour range, not one canned result.
- **Build-your-own-MR** — toggle build mode and click file nodes in the 3D graph to
  compose a change, then analyze it live.
- **The deliverable, made visible** — a tabbed intelligence panel (Risk · Split · Blast ·
  Plan · Comment). The **Comment** tab renders the exact GitLab-styled report the Reviewer
  would post, with a Post-to-MR / File-issue action.
- **Install & configure it (the other half of usability)** — a **30-second**
  [QUICKSTART](QUICKSTART.md): `make install` → `make demo`. Every setting has a working
  default in [.env.example](.env.example); the one config surface is
  [`agents/config.py`](agents/config.py).
- **The workflow makes sense** — point a GitLab MR webhook at `POST /webhook/mr` and
  opening an MR auto-triggers the flow and posts the comment. Zero manual steps.

### 📈 Potential Impact
- Pre-merge change-impact is **universal** — every team that reviews MRs has this problem.
- The skill is **self-contained and MIT**, so anyone replicates it with a one-line install
  and AI-Catalog publish ([`skills/blast-radius/SKILL.md`](skills/blast-radius/SKILL.md)).
- **Carbon ribbon** ([`server/carbon.py`](server/carbon.py)) — estimates the CI-rerun
  footprint a broad MR triggers (`pipelines × avg job-min × gCO₂/min`). The methodology is
  documented honestly and the factor is a conservative, configurable placeholder — no
  overclaiming.

### 💡 Quality of the Idea — *beyond blast radius*
Plain blast radius is the obvious Orbit demo. Tremor adds **two capabilities Orbit does
not showcase**, turning an obvious use case into a new one:

1. **Temporal / predictive risk** ([`agents/historian.py`](agents/historian.py)) — reads
   the graph's *history* (prior incidents, pipeline failures, MRs on the affected nodes)
   and forecasts an incident propensity per node. The map becomes a **forecast**.
2. **Counterfactual decomposition** ([`agents/decomposer.py`](agents/decomposer.py)) — the
   agent proposes splitting the MR into 2–3 smaller MRs that isolate the high-risk subgraph
   and shrink the worst-case blast. In the demo this drops the blast **10 → 4 (−60%)** and
   the 3D graph re-arranges to prove it. The graph stops being a map and becomes a
   **planning surface**.

---

## Quickstart

```bash
make install      # backend (+ web if npm present), copies .env
make demo         # FastAPI :8000 + dashboard :3000, seeds the graph
# open http://localhost:3000 → click "⚡ Detonate"
```

Backend only (no Node): `make backend`, then
`curl -N -X POST localhost:8000/analyze -d '{"mr_ref":"demo"}'`.

Full details: [QUICKSTART.md](QUICKSTART.md).

## The skill (Duo Agent Platform)

[`skills/blast-radius/SKILL.md`](skills/blast-radius/SKILL.md) is a self-contained,
MIT-licensed Duo Agent Platform skill — name, triggers (`merge_request.*`), Orbit
context, and tool grants (`orbit.get_graph_schema` / `orbit.query_graph`) in the
frontmatter; the published agent's full definition (system prompt + tools) is mirrored in
[`skills/blast-radius/agent.yml`](skills/blast-radius/agent.yml).

**Published to the AI Catalog:** https://gitlab.com/explore/ai-catalog/agents/1012041 —
on a GitLab instance with the Duo Agent Platform enabled, import it via **Explore → AI
Catalog** (Maintainer/Owner role) to publish and share it across projects. The flow itself
runs today against any Orbit transport — no platform setup needed.

## Connect to live Orbit

Runs offline by default. To point at real Orbit (REST / remote CLI / `glab` local / MCP)
and prove it in one command, see [docs/ORBIT.md](docs/ORBIT.md):

```bash
make orbit-check T=glab     # real Orbit query, no GitLab account needed
```

## Architecture

```
agents/      cartographer · historian · risk_scorer · decomposer · mitigation_planner
             reviewer · orchestrator (SSE flow) · orbit_adapter (5 transports)
             orbit_query (real DSL/SQL) · summarizer · llm · scenarios · models · config
server/      FastAPI: /analyze (SSE) · /graph · /report · /webhook/mr · /scenarios · /health
             carbon.py (CI-rerun footprint) · gitlab_client.py (MR comment / issue)
web/         Next.js + React Three Fiber 3D dashboard, live-driven by the SSE stream
skills/      blast-radius/SKILL.md  — Duo Agent Platform skill
fixtures/    sample_graph.json · sample_history.json  — offline demo data
tests/       119 tests   ·   .gitlab-ci.yml runs them
```

## API

| Endpoint | Purpose |
|---|---|
| `POST /analyze` | run the flow, stream SSE events (`flow_started`, `node_discovered`, `edge_traversed`, `history_flagged`, `risk_scored`, `decomposition_ready`, `plan_ready`, `review_ready`, `done`) |
| `GET /scenarios` | curated demo MRs for the scenario selector |
| `GET /graph` | full Orbit lifecycle graph (base layer for the UI) |
| `GET /report` | full `BlastReport` JSON (non-streaming) |
| `POST /webhook/mr` | signature-verified GitLab MR webhook → auto-trigger |
| `GET /health` | liveness + active transport |

## Configure

All thresholds live in [`agents/config.py`](agents/config.py) / `.env`:
`ORBIT_TRANSPORT`, `BLAST_MAX_DEPTH`, `REVIEWER_CONFIDENCE_THRESHOLD`, risk weights,
carbon factors. No secrets in the repo; the offline path needs none.

## Tests

```bash
make test      # 119 passing
```

## License

[MIT](LICENSE).

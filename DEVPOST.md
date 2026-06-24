# Tremor — Predictive blast-radius intelligence for GitLab Orbit

> The instant a merge request opens, Tremor queries GitLab Orbit to compute the
> change's **blast radius**, predicts incident risk from the graph's **history**, and
> proposes a **safer way to split** the MR — then posts the report back to the MR.

**Track:** Showcase · **License:** MIT · **Tagline:** Predictive blast-radius
intelligence for GitLab Orbit.

---

## The developer pain point

A diff shows you *lines*. It never shows you **blast radius**. Before merging, the
questions that actually matter are the hardest to answer:

- What does this change *reach* — which services, pipelines, and teams downstream?
- Who actually needs to review it?
- Has this code been fragile before?
- Could we ship it more safely by splitting it?

So reviewers approve blind, over-broad MRs bundle a risky change with trivial edits
(making the whole thing risky), and incidents that the history *predicted* slip
through. The context exists — it's in the graph — but no one queries it at review time.

## How Tremor fixes it

Tremor is a **GitLab Duo Agent Platform flow** (six cooperating agents + a
router/guard) that runs the moment an MR opens and **acts** — it doesn't chat:

1. **Cartographer** queries **Orbit** (`get_graph_schema`, then `query_graph` with
   Orbit's traversal DSL) for callers, transitive dependents, triggered pipelines and
   owners → a typed blast-radius graph.
2. **Historian** reads the graph's **history** (incidents, pipeline failures, prior
   MRs on the affected nodes) and forecasts a per-node incident propensity.
3. **Risk Scorer** blends blast geometry + history into an explainable 0–100 score.
4. **Decomposer** proposes splitting the MR into 2–3 smaller MRs that isolate the
   high-risk subgraph and **shrink the worst-case blast** (10 → 4, −60% in the demo).
5. **Mitigation Planner** lists the exact owners to tag (with reasons), tests to add,
   and a staged rollout.
6. **Reviewer** (guard): high confidence → posts the report as an **MR comment**;
   low confidence → **files an issue** for human review. It never posts an unverified
   map as authoritative.

## What changes for the developer

- They open an MR and immediately get a **map + a risk score + a concrete safer plan**
  — automatically, as a comment, with zero manual steps.
- Over-broad MRs get **decomposed** so the risky part ships and reviews on its own.
- Historically fragile code is **flagged before** it breaks again.
- Needless CI re-runs (and their carbon cost) are caught **pre-merge**.

## How we built it

- **Backend:** Python · FastAPI · pydantic · SSE streaming. Six agents behind a
  model-agnostic LLM client that degrades to deterministic heuristics — so it runs
  with **zero credentials**.
- **Meaningful Orbit use — five interchangeable transports**, all speaking Orbit's
  real wire format: **REST** (`POST /api/v4/orbit/query`, Bearer, traversal DSL),
  **CLI remote** (`glab orbit remote query`), **glab local** (`glab orbit local
  index` + `sql` over `gl_definition`/`gl_edge`), **MCP** (`query_graph` /
  `get_graph_schema`), and an offline **fixture** path. `make orbit-check T=<t>`
  proves any of them live.
- **Frontend:** a scrollable product page with an embedded **3D dependency-graph
  console** (Next.js · React Three Fiber · bloom post-processing) driven live by the
  agents' SSE stream — the changed node detonates, a shockwave propagates along the
  real edges Orbit returns, and the graph re-arranges when you apply the safer split.
- **Quality:** typed end-to-end, **119 tests**, CI (`.gitlab-ci.yml`), MIT.

## Why the idea is new — *beyond blast radius*

Plain blast radius is the obvious Orbit demo. Tremor adds two capabilities Orbit
doesn't showcase, turning a map into (1) a **forecast** — temporal/predictive risk
from graph history — and (2) a **planning surface** — counterfactual decomposition
that proposes a smaller-blast way to ship the same change.

## Impact & replicability

Pre-merge change-impact is universal. The skill is **self-contained and MIT** and
**published to the AI Catalog**, so any team can adopt it with a one-line install and
an MR-open webhook. It estimates the CI-rerun carbon footprint it saves, with an
honest, configurable methodology.

## What's next

- Map the blast onto Orbit's full SDLC entities (work items, security findings,
  environments), not just code definitions.
- Learn risk weights per-project from actual incident outcomes.
- Auto-open the proposed split MRs, not just recommend them.

## Try it

```bash
make install && make demo     # http://localhost:3000 — runs fully offline
make orbit-check T=glab       # prove live Orbit (glab local; no account)
```

**Links:** GitLab project: `<url>` · AI Catalog artifact: `<url>` · Demo video: `<url>`

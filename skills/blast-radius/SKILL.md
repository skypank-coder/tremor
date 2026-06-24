---
name: blast-radius
description: >-
  On every merge request, query GitLab Orbit to compute the change's blast radius,
  predict incident risk from the graph's history, and propose a safer way to split
  the MR so the blast radius shrinks. Posts a report as an MR comment (high
  confidence) or files an issue for human review (low confidence).
version: 1.0.0
license: MIT
triggers:
  - merge_request.open
  - merge_request.reopen
  - merge_request.update
context:
  - orbit
tools:
  - orbit.get_graph_schema
  - orbit.query_graph
---

# Tremor — Blast Radius

**Predictive blast-radius intelligence for GitLab Orbit.** The instant a merge
request opens, this skill maps the *full* blast radius of the change from the Orbit
lifecycle graph, then goes beyond a static map:

1. **Cartographer** queries Orbit (`get_graph_schema` once, then `query_graph`) for
   direct callers, transitive downstream dependents, triggered pipelines, and
   CODEOWNERS — returning a typed blast graph.
2. **Historian** reads the graph's *history* (prior MRs, incidents, pipeline
   failures on the affected nodes) and computes an incident-propensity forecast.
   *(non-obvious Orbit capability #1: prediction, not just a map.)*
3. **Risk Scorer** blends blast geometry + history into a 0–100 score with a
   per-factor breakdown.
4. **Decomposer** proposes splitting the MR into 2–3 smaller MRs that isolate the
   high-risk subgraph and shrink the worst-case blast radius.
   *(non-obvious Orbit capability #2: the graph as a planning surface.)*
5. **Mitigation Planner** lists the exact cross-repo owners to tag (with reasons),
   tests to add, and a staged rollout order.
6. **Reviewer** (router/guard): if confidence ≥ threshold, posts the report as an MR
   comment; otherwise files an issue for human review. Never posts an unverified map.

## How it uses Orbit

The Cartographer calls `get_graph_schema`, then `query_graph` with Orbit's real
**traversal DSL** (REST/CLI/MCP) or SQL over `gl_definition`/`gl_edge` (Orbit Local):

```json
{"query": {"query_type": "traversal",
           "node": {"id": "d", "entity": "Definition",
                    "columns": ["id", "name", "path", "kind"],
                    "filters": {"path": {"op": "starts_with", "value": "group/proj/"}}},
           "limit": 500},
 "format": "raw"}
```

The skill talks to Orbit through one adapter with five interchangeable transports
(`local` / `glab` / `rest` / `cli` / `mcp`), selected by `ORBIT_TRANSPORT`. Verify
any of them with `make orbit-check T=<transport>`.

## Install

This folder is a self-contained Duo Agent Platform skill. On a GitLab instance with the
Duo Agent Platform enabled, import it through the **AI Catalog** (top bar → Explore → AI
Catalog; Maintainer/Owner role) to publish and share it across projects.

To run the flow directly (no platform setup), point a GitLab **Merge Request** webhook at
your Tremor deployment's `POST /webhook/mr` (secret = `WEBHOOK_SECRET`). Opening an MR
then triggers the flow automatically.

## Configure

All thresholds live in [`agents/config.py`](../../agents/config.py) and `.env`:
`BLAST_MAX_DEPTH`, `REVIEWER_CONFIDENCE_THRESHOLD`, risk weights, carbon factors.

## Try it offline (zero credentials)

```bash
make demo        # boots backend + dashboard, seeds a blast graph from fixtures
```

## Publish to the AI Catalog (replicate this)

This skill folder is self-contained and MIT-licensed. To share it so any team can adopt
pre-merge blast-radius analysis, import this `SKILL.md` via the **AI Catalog** (Explore →
AI Catalog) on a GitLab instance with the Duo Agent Platform enabled, then publish the
catalog item. (The AI Catalog is a web-UI flow — there is no `glab` publish command.)

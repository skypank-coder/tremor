# Quickstart — 30 seconds to a detonation

Tremor runs **fully offline** by default (`ORBIT_TRANSPORT=local`). No GitLab token,
no Orbit group, no LLM key required — the demo seeds a blast graph from this repo and
the bundled fixtures.

## The 30-second install

```bash
make install        # 1. installs backend (+ web if npm present), copies .env
make demo           # 2. boots FastAPI :8000 + dashboard :3000, seeds the graph
# open http://localhost:3000  →  click "Detonate"
```

That's it. Three lines. The dashboard streams live agent progress over SSE and the
changed node detonates a shockwave along the real edges Orbit returns.

### Backend only (no Node installed)

```bash
make install
make backend        # FastAPI on :8000
curl -N -X POST localhost:8000/analyze -H 'content-type: application/json' \
     -d '{"mr_ref":"demo"}'        # watch the SSE event stream
```

## Configure (optional)

Everything has a working default in [.env.example](.env.example). Copy it and edit only
what you need:

```bash
cp .env.example .env
```

| Key | Default | What it does |
|-----|---------|--------------|
| `ORBIT_TRANSPORT` | `local` | `local` / `mcp` / `rest` / `cli` — how we talk to Orbit |
| `BLAST_MAX_DEPTH` | `4` | how deep the blast traversal goes |
| `REVIEWER_CONFIDENCE_THRESHOLD` | `0.7` | ≥ → comment on MR; < → open an issue |
| `CARBON_GCO2_PER_CI_MINUTE` | `12` | CI-rerun carbon estimate factor |

Tunable thresholds and risk weights live in one obvious place:
[agents/config.py](agents/config.py).

## The skill on the GitLab Duo Agent Platform

[skills/blast-radius/SKILL.md](skills/blast-radius/SKILL.md) is a self-contained,
MIT-licensed skill (triggers, Orbit context, and tool grants in its frontmatter). On a
GitLab instance with the Duo Agent Platform enabled, import it via **Explore → AI
Catalog** to publish and share it. The flow runs offline today without any platform setup.

## The auto-trigger workflow

Point a GitLab **Merge Request** webhook at `POST /webhook/mr` (secret =
`WEBHOOK_SECRET`). Opening or updating an MR then runs the flow automatically and
posts the blast report as an MR comment — zero manual steps.

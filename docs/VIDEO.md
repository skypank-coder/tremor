# Demo video shot list (≤ 3:00)

Public YouTube/Vimeo. **No copyrighted music, no third-party trademarks.** Judges may
stop at 3:00 — front-load the proof.

Setup before recording (macOS/Linux):
```bash
make demo                       # backend :8000 + dashboard :3000
glab orbit local --install && glab orbit local index .   # for the live-Orbit shot
```

Setup before recording (Windows / no `make`, 3 terminals):
```powershell
python -m uvicorn server.main:app --port 8000      # terminal 1 (backend)
cd web; npm run dev                                 # terminal 2 (dashboard :3000)
glab orbit local index .                            # terminal 3, then:
$env:ORBIT_TRANSPORT="glab"; python scripts/verify_orbit.py --transport glab
# ^ prints the traversal DSL + ~946 nodes / 919 edges (transport=glab) — the live-Orbit shot
```
Check `http://localhost:8000/health` shows `"llm_enabled": true` (Groq key set) so the
MR comment includes the 🤖 executive summary.

---

### 0:00–0:20 — Hook (landing hero)
Scroll the top of `http://localhost:3000`. Voice-over:
> "A diff shows you lines — not blast radius. Tremor reads GitLab Orbit's lifecycle
> graph the moment a merge request opens, and tells you what the change will break,
> how risky it is, and how to ship it more safely."

### 0:20–0:40 — Prove it uses Orbit (live)
Cut to a terminal:
```bash
make orbit-check T=glab
```
Show the printed **traversal DSL** and the real graph it returns. Voice-over:
> "It really queries Orbit — here via `glab orbit local` over the knowledge graph.
> REST, remote CLI, and MCP transports ship too."

### 0:40–1:10 — How it works (agent flow)
Scroll to the "How it works" section; pan the six agent boxes. Voice-over names each:
> "Six agents in a Duo flow: Cartographer maps the blast from Orbit, Historian
> predicts risk from history, Risk Scorer explains it, Decomposer proposes a safer
> split, Planner lists owners and tests, Reviewer posts the result."

### 1:10–1:55 — The detonation (money shot #1)
In the embedded demo, pick **Over-broad MR** → click **⚡ Detonate**. Show the agent
timeline lighting up, the shockwave propagating ring-by-ring, history nodes pulsing,
the risk gauge counting to **64 (high)**. Voice-over:
> "Ground zero detonates; the shockwave follows the real edges Orbit returned. Amber
> rings are nodes that caused incidents before — predicted, not guessed."

### 1:55–2:25 — The safer split (money shot #2)
On the Split tab, click **✂ Apply safer split**. Show the graph re-arrange into 3
clusters and **10 → 4 (−60%)**. Voice-over:
> "This MR bundles three unrelated changes. Tremor splits it so the security-critical
> change ships alone — worst-case blast drops 60%. The graph is now a planning surface."

### 2:25–2:45 — The action (the deliverable)
Open the **Comment** tab; show the rendered GitLab-style MR report; click **Post to
MR**. Voice-over:
> "High confidence, so it posts the full report to the MR automatically. Low
> confidence and it files an issue instead — it never posts an unverified map."

### 2:45–3:00 — Close
Quick cuts: the Sparse scenario routing to an issue, then the README badges
(MIT · 119 tests · AI Catalog). Voice-over:
> "MIT-licensed, published to the AI Catalog, one-line install. Tremor — predictive
> blast-radius intelligence for GitLab Orbit."

---

Tips: 1440p, hide bookmarks/personal tabs, `prefers-reduced-motion` off for the
detonation, and do a silent dry-run so the SSE timing lines up with your narration.

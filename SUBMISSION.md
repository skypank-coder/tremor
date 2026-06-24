# Tremor — Submission checklist (GitLab Transcend Hackathon · Showcase Track)

Deadline: **June 24, 2026, 2:00 PM ET.** Track: **Showcase** (optionally also Contribute).

This file is the single source of truth for getting Tremor submitted and compliant.
Everything marked **[code ✓]** is already done in this repo; **[you]** needs your
GitLab/Devpost access.

---

## Rules → status map

| Rule | Status |
|---|---|
| Working agent / flow / skill on Duo Agent Platform | **[code ✓]** 6-agent flow + `skills/blast-radius/SKILL.md` |
| Meaningfully uses Orbit (API / CLI / skill) | **[code ✓]** 5 transports, real DSL — see `docs/ORBIT.md` |
| Performs an action/automation, not chat | **[code ✓]** posts MR comment / files issue (Reviewer) |
| MIT licensed | **[code ✓]** `LICENSE` |
| Tells a story (pain → fix → what changes) | **[code ✓]** README + `DEVPOST.md` |
| Published to AI Catalog (optional — not a rule) | **[you]** — see step 2 |
| Provisioned **open-source MIT GitLab project** + link | **[you]** — see step 1 |
| Devpost submission (description) | **[you]** — text ready in `DEVPOST.md` |
| **≤3-min public demo video** (no copyrighted music/TM) | **[you]** — script in `docs/VIDEO.md` |

---

## Step 1 — Provision the GitLab project and push

```bash
# create the project in your hackathon namespace (UI or glab), then:
git init && git add -A && git commit -m "Tremor — predictive blast-radius intelligence for GitLab Orbit"
git remote add origin https://gitlab.com/<your-namespace>/tremor.git
git push -u origin main
```

Confirm `LICENSE` (MIT) is detected at the repo root. Make the project **public**.

## Step 2 — Publish the skill to the AI Catalog (optional, not required by the rules)

The official rules require a public MIT repo + description + video — **not** an AI-Catalog
listing. The skill artifact already lives in the public repo
([`skills/blast-radius/SKILL.md`](skills/blast-radius/SKILL.md)). To additionally publish
it on a GitLab instance that has the **Duo Agent Platform** enabled (strengthens the
"reusable / replicable" story):

1. Top bar → **Explore → AI Catalog** (needs Maintainer/Owner role + Duo Agent Platform).
2. Create an agent/flow from `SKILL.md`, set it to the published/shared visibility.
3. Copy the catalog item URL — optionally paste it into Devpost.

> Note: there is no `glab` CLI command to publish to the AI Catalog; it is a web-UI flow.

## Step 3 — Prove live Orbit (for the video)

Lowest-friction, no account needed:

```bash
glab orbit local --install
glab orbit local index .
make orbit-check T=glab        # shows a real Orbit query returning the code graph
```

(Or `T=rest` with `ORBIT_TOKEN` set — see `docs/ORBIT.md`.)

## Step 4 — Record the demo (≤3 min)

Follow `docs/VIDEO.md`. Upload to YouTube/Vimeo, set **public**, no copyrighted
music or third-party trademarks.

## Step 5 — Devpost

Paste `DEVPOST.md` into the submission. Attach: GitLab project URL, AI Catalog
artifact URL, video URL. Submit before the deadline.

---

## Pre-submit sanity (run locally)

```bash
make test            # 119 passing
make demo            # http://localhost:3000 → Detonate → Apply safer split
make orbit-check     # Orbit integration smoke test
```

## (Optional) Contribute Track

Separately, a merged MR to a GitLab project carrying the `orbit::hackathon` label
qualifies for the Contribute Track (max 5 per person). Independent of this Showcase
submission.

"""Tremor FastAPI server.

Endpoints:
  POST /analyze       run the flow, stream SSE events (drives the 3D dashboard)
  GET  /graph         the full Orbit lifecycle graph (base layer for the UI)
  GET  /report        the full BlastReport as JSON (non-streaming)
  POST /webhook/mr    GitLab MR webhook (signature-verified) → auto-trigger
  GET  /health        liveness + which transport is active
"""

from __future__ import annotations

import hmac
import json
from hashlib import sha256

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sse_starlette.sse import EventSourceResponse

from agents.config import get_settings
from agents.models import MRDiff
from agents.orbit_adapter import make_adapter
from agents.orchestrator import DEMO_DIFF, Orchestrator
from agents.scenarios import SCENARIOS, get_scenario, scenario_to_diff
from server.gitlab_client import create_issue, post_mr_note

app = FastAPI(title="Tremor", description="Predictive blast-radius intelligence for GitLab Orbit.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _orchestrator() -> Orchestrator:
    return Orchestrator(make_adapter())


def _diff_from_payload(payload: dict | None) -> MRDiff:
    if not payload:
        return DEMO_DIFF
    # 1) a named scenario id
    scenario_id = payload.get("scenario")
    if scenario_id:
        sc = get_scenario(scenario_id)
        if sc:
            return scenario_to_diff(sc)
    # 2) a custom set of changed files ("build your own MR")
    if payload.get("changed_files"):
        return MRDiff(
            mr_ref=payload.get("mr_ref", "custom MR"),
            title=payload.get("title", "Custom merge request"),
            changed_files=payload.get("changed_files", []),
            changed_symbols=payload.get("changed_symbols", []),
        )
    # 3) nothing concrete → the curated default
    return DEMO_DIFF


@app.get("/health")
def health() -> dict:
    s = get_settings()
    return {
        "status": "ok",
        "product": "Tremor",
        "transport": s.orbit_transport,
        "llm_enabled": s.llm_enabled,
    }


@app.get("/scenarios")
def scenarios() -> JSONResponse:
    """Curated demo MRs for the dashboard's scenario selector."""
    return JSONResponse({"scenarios": [s.model_dump() for s in SCENARIOS]})


@app.get("/graph")
def graph() -> JSONResponse:
    """Full Orbit graph — the base layer the dashboard renders before detonation.

    On the local path we render the curated fixture graph (not the repo-indexed
    augmentation) so the constellation is clean and fully team-coloured for the UI.
    """
    if get_settings().orbit_transport == "local":
        from agents.orbit_adapter import LocalAdapter

        adapter = LocalAdapter(index_repo=False)
    else:
        adapter = make_adapter()
    g = adapter.query_graph("MATCH (n) RETURN n", {})
    return JSONResponse(
        {
            "nodes": [n.model_dump() for n in g.nodes],
            "edges": [e.model_dump() for e in g.edges],
            "transport": g.transport,
        }
    )


@app.get("/report")
def report() -> JSONResponse:
    rep = _orchestrator().run(DEMO_DIFF)
    return JSONResponse(json.loads(rep.model_dump_json()))


@app.post("/analyze")
async def analyze(request: Request) -> EventSourceResponse:
    try:
        payload = await request.json()
    except Exception:
        payload = None
    diff = _diff_from_payload(payload)
    pace = float((payload or {}).get("pace", 0.12)) if payload else 0.12
    orch = _orchestrator()

    async def gen():
        async for ev in orch.stream(diff, pace=pace):
            yield {"event": ev["event"], "data": json.dumps(ev["data"])}

    return EventSourceResponse(gen())


def _verify_signature(secret: str, token_header: str | None, body: bytes) -> bool:
    """GitLab sends the configured secret in X-Gitlab-Token. We accept either a
    direct token match or an HMAC-SHA256 of the body (some setups sign payloads)."""
    if not token_header:
        return False
    if hmac.compare_digest(token_header, secret):
        return True
    digest = hmac.new(secret.encode(), body, sha256).hexdigest()
    return hmac.compare_digest(token_header, digest)


@app.post("/webhook/mr")
async def webhook_mr(
    request: Request,
    x_gitlab_token: str | None = Header(default=None),
    x_gitlab_event: str | None = Header(default=None),
) -> JSONResponse:
    """GitLab Merge Request webhook → auto-trigger the flow with zero manual steps."""
    body = await request.body()
    s = get_settings()
    if not _verify_signature(s.webhook_secret, x_gitlab_token, body):
        raise HTTPException(status_code=401, detail="invalid webhook signature")

    try:
        payload = json.loads(body or b"{}")
    except Exception:
        payload = {}

    attrs = payload.get("object_attributes", {})
    action = attrs.get("action")
    if payload.get("object_kind") == "merge_request" and action not in ("open", "reopen", "update"):
        return JSONResponse({"status": "ignored", "action": action})

    diff = MRDiff(
        mr_ref=f"!{attrs.get('iid', 'mr')}",
        title=attrs.get("title", ""),
        changed_files=payload.get("changed_files", DEMO_DIFF.changed_files),
    )
    report = _orchestrator().run(diff)

    # The Reviewer's decision, carried out for real: comment on the MR (high
    # confidence) or open an issue (low confidence). No-ops without a write token.
    project_id = (payload.get("project", {}) or {}).get("id") or get_settings().gitlab_project_id
    posted = None
    try:
        if report.review.action.value == "comment":
            note = post_mr_note(project_id, attrs.get("iid"), report.review.markdown)
            posted = "comment" if note else None
        else:
            issue = create_issue(project_id, report.review.title, report.review.markdown)
            posted = "issue" if issue else None
    except Exception:
        posted = None  # never fail the webhook on a write error

    return JSONResponse(
        {
            "status": "analyzed",
            "mr_ref": diff.mr_ref,
            "review_action": report.review.action.value,
            "posted_to_gitlab": posted,
            "risk": report.risk.score,
            "blast_size": report.blast.size,
            "decomposition_reduction_pct": report.decomposition.reduction_pct,
        }
    )

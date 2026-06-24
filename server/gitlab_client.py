"""Minimal GitLab write client — the Reviewer agent's hands.

Posts the blast report back to GitLab: a note on the merge request (high confidence)
or a new issue (low confidence). Used by the MR webhook so opening an MR results in a
real comment with zero manual steps. No-ops cleanly when no write token is set, so
local/offline runs and tests never make network calls.
"""

from __future__ import annotations

import httpx

from agents.config import get_settings


def _headers(token: str) -> dict:
    return {"PRIVATE-TOKEN": token, "Content-Type": "application/json"}


def post_mr_note(project_id: str | int, mr_iid: str | int, body: str) -> dict | None:
    """Create a comment on a merge request. Returns the created note, or None."""
    s = get_settings()
    token = s.gitlab_token
    if not token or not project_id or not mr_iid:
        return None
    url = (
        f"{s.orbit_base_url.rstrip('/')}/api/v4/projects/{project_id}"
        f"/merge_requests/{mr_iid}/notes"
    )
    with httpx.Client(timeout=20) as client:
        r = client.post(url, json={"body": body}, headers=_headers(token))
        r.raise_for_status()
        return r.json()


def create_issue(project_id: str | int, title: str, body: str) -> dict | None:
    """Open an issue for human review. Returns the created issue, or None."""
    s = get_settings()
    token = s.gitlab_token
    if not token or not project_id:
        return None
    url = f"{s.orbit_base_url.rstrip('/')}/api/v4/projects/{project_id}/issues"
    with httpx.Client(timeout=20) as client:
        r = client.post(
            url, json={"title": title, "description": body}, headers=_headers(token)
        )
        r.raise_for_status()
        return r.json()

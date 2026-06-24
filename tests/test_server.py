import hmac
import json
from hashlib import sha256

from fastapi.testclient import TestClient

from agents.config import get_settings
from server.main import app

client = TestClient(app)


def test_health_ok():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["product"] == "Tremor"


def test_graph_endpoint_returns_graph():
    r = client.get("/graph")
    assert r.status_code == 200
    body = r.json()
    assert len(body["nodes"]) >= 20
    assert len(body["edges"]) >= 20


def test_report_endpoint():
    r = client.get("/report")
    assert r.status_code == 200
    body = r.json()
    assert body["risk"]["score"] >= 0
    assert body["decomposition"]["original_blast_size"] >= body["decomposition"]["projected_max_blast_size"]


def test_analyze_streams_sse():
    with client.stream("POST", "/analyze", json={"pace": 0}) as r:
        events = [l[7:].strip() for l in r.iter_lines() if l.startswith("event: ")]
    assert events[0] == "flow_started"
    assert events[-1] == "done"
    assert "risk_scored" in events


def test_webhook_rejects_bad_token():
    r = client.post("/webhook/mr", headers={"X-Gitlab-Token": "wrong"}, content=b"{}")
    assert r.status_code == 401


def test_webhook_accepts_direct_token():
    secret = get_settings().webhook_secret
    payload = json.dumps(
        {"object_kind": "merge_request", "object_attributes": {"iid": 7, "action": "open", "title": "t"}}
    )
    r = client.post("/webhook/mr", headers={"X-Gitlab-Token": secret}, content=payload)
    assert r.status_code == 200
    assert r.json()["review_action"] in ("comment", "issue")


def test_webhook_accepts_hmac_signature():
    secret = get_settings().webhook_secret
    body = json.dumps(
        {"object_kind": "merge_request", "object_attributes": {"iid": 8, "action": "open"}}
    ).encode()
    sig = hmac.new(secret.encode(), body, sha256).hexdigest()
    r = client.post("/webhook/mr", headers={"X-Gitlab-Token": sig}, content=body)
    assert r.status_code == 200


def test_webhook_ignores_non_open_action():
    secret = get_settings().webhook_secret
    payload = json.dumps(
        {"object_kind": "merge_request", "object_attributes": {"iid": 9, "action": "close"}}
    )
    r = client.post("/webhook/mr", headers={"X-Gitlab-Token": secret}, content=payload)
    assert r.status_code == 200
    assert r.json()["status"] == "ignored"

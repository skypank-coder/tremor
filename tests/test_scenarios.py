import pytest
from fastapi.testclient import TestClient

from agents.orchestrator import Orchestrator
from agents.scenarios import SCENARIOS, get_scenario, scenario_to_diff
from server.main import app

client = TestClient(app)


def test_four_curated_scenarios():
    assert len(SCENARIOS) == 4
    ids = {s.id for s in SCENARIOS}
    assert {"overbroad", "coupled", "routine", "sparse"} == ids


def test_scenarios_endpoint():
    r = client.get("/scenarios")
    assert r.status_code == 200
    data = r.json()["scenarios"]
    assert len(data) == 4
    for s in data:
        assert s["title"] and s["tag"] and s["narrative"]


def test_get_scenario_lookup():
    assert get_scenario("overbroad") is not None
    assert get_scenario("nope") is None


@pytest.mark.parametrize("sid", ["overbroad", "coupled", "routine", "sparse"])
def test_each_scenario_runs(adapter, sid):
    sc = get_scenario(sid)
    report = Orchestrator(adapter).run(scenario_to_diff(sc))
    assert 0 <= report.risk.score <= 100
    assert report.review.action in ("comment", "issue")


def test_overbroad_scenario_splits():
    sc = get_scenario("overbroad")
    report = Orchestrator().run(scenario_to_diff(sc))
    assert report.decomposition.projected_max_blast_size < report.decomposition.original_blast_size


def test_sparse_scenario_routes_to_issue():
    sc = get_scenario("sparse")
    report = Orchestrator().run(scenario_to_diff(sc))
    # an unfamiliar/sparse change yields low confidence → human review
    assert report.review.action.value == "issue"


def test_payload_routing_scenario_id():
    # Unit-level: the /analyze payload router resolves a scenario id to its diff.
    from server.main import _diff_from_payload

    diff = _diff_from_payload({"scenario": "coupled"})
    assert set(diff.changed_files) == {"auth/session.py", "auth/middleware.py"}


def test_payload_routing_custom_files():
    from server.main import _diff_from_payload

    diff = _diff_from_payload({"changed_files": ["auth/session.py"], "mr_ref": "custom"})
    assert diff.changed_files == ["auth/session.py"]
    assert diff.mr_ref == "custom"


def test_payload_routing_default():
    from server.main import _diff_from_payload

    diff = _diff_from_payload({})
    assert diff.changed_files  # falls back to the curated default MR


def test_payload_routing_unknown_scenario_falls_through():
    from server.main import _diff_from_payload

    diff = _diff_from_payload({"scenario": "nope"})
    assert diff.changed_files  # unknown id → default, not a crash

import pytest

from agents.orchestrator import DEMO_DIFF, Orchestrator


def test_run_produces_full_report(adapter):
    report = Orchestrator(adapter).run(DEMO_DIFF)
    assert report.blast.size > 0
    assert 0 <= report.risk.score <= 100
    assert report.mitigation.owners_to_review
    assert report.carbon.pipelines == len(report.blast.pipelines)
    assert report.review.action in ("comment", "issue")


def test_run_decomposition_improves(adapter):
    report = Orchestrator(adapter).run(DEMO_DIFF)
    assert report.decomposition.projected_max_blast_size < report.decomposition.original_blast_size


@pytest.mark.asyncio
async def test_stream_event_ordering(adapter):
    events = []
    async for ev in Orchestrator(adapter).stream(DEMO_DIFF, pace=0):
        events.append(ev["event"])

    assert events[0] == "flow_started"
    assert events[-1] == "done"
    # phase milestones occur in causal order
    order = [e for e in events if e in (
        "blast_ready", "history_ready", "risk_scored",
        "decomposition_ready", "plan_ready", "review_ready",
    )]
    assert order == [
        "blast_ready", "history_ready", "risk_scored",
        "decomposition_ready", "plan_ready", "review_ready",
    ]


@pytest.mark.asyncio
async def test_stream_has_six_agents(adapter):
    starts = []
    async for ev in Orchestrator(adapter).stream(DEMO_DIFF, pace=0):
        if ev["event"] == "agent_started":
            starts.append(ev["data"]["agent"])
    assert starts == [
        "cartographer", "historian", "risk_scorer",
        "decomposer", "mitigation_planner", "reviewer",
    ]


@pytest.mark.asyncio
async def test_stream_node_events_match_blast(adapter):
    discovered = 0
    blast_size = None
    async for ev in Orchestrator(adapter).stream(DEMO_DIFF, pace=0):
        if ev["event"] == "node_discovered":
            discovered += 1
        if ev["event"] == "blast_ready":
            blast_size = len(ev["data"]["blast"]["nodes"])
    assert discovered == blast_size


@pytest.mark.asyncio
async def test_stream_done_carries_report(adapter):
    last = None
    async for ev in Orchestrator(adapter).stream(DEMO_DIFF, pace=0):
        last = ev
    assert last["event"] == "done"
    assert "report" in last["data"]
    assert last["data"]["report"]["risk"]["score"] >= 0

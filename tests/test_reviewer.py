from agents.mitigation_planner import MitigationPlanner
from agents.models import ReviewAction
from agents.reviewer import Reviewer
from server.carbon import estimate_carbon


def _bundle(blast, history, risk):
    mitigation = MitigationPlanner().plan(blast, risk, history)
    carbon = estimate_carbon(len(blast.pipelines))
    return mitigation, carbon


def test_high_confidence_routes_to_comment(blast, history, risk, decomposer, demo_diff):
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    mitigation, carbon = _bundle(blast, history, risk)
    decision = Reviewer(threshold=0.5).decide(
        "!1", blast, history, risk, decomp, mitigation, carbon
    )
    assert decision.action == ReviewAction.comment
    assert "Tremor" in decision.markdown


def test_low_confidence_routes_to_issue(blast, history, risk, decomposer, demo_diff):
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    mitigation, carbon = _bundle(blast, history, risk)
    # threshold above any achievable confidence forces the issue path
    decision = Reviewer(threshold=1.01).decide(
        "!1", blast, history, risk, decomp, mitigation, carbon
    )
    assert decision.action == ReviewAction.issue
    assert "below" in decision.markdown.lower()


def test_markdown_contains_key_sections(blast, history, risk, decomposer, demo_diff):
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    mitigation, carbon = _bundle(blast, history, risk)
    md = Reviewer.render_markdown("!1", blast, history, risk, decomp, mitigation, carbon)
    assert "blast-radius report" in md.lower()
    assert "risk" in md.lower()
    assert "safer split" in md.lower()
    assert "mitigation plan" in md.lower()
    assert "co₂" in md.lower()


def test_decision_records_threshold(blast, history, risk, decomposer, demo_diff):
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    mitigation, carbon = _bundle(blast, history, risk)
    decision = Reviewer(threshold=0.7).decide(
        "!42", blast, history, risk, decomp, mitigation, carbon
    )
    assert decision.threshold == 0.7
    assert "!42" in decision.title


def test_reduction_shown_when_improved(blast, history, risk, decomposer, demo_diff):
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    mitigation, carbon = _bundle(blast, history, risk)
    md = Reviewer.render_markdown("!1", blast, history, risk, decomp, mitigation, carbon)
    if decomp.improves:
        assert "→" in md

def test_propensity_in_unit_range(historian, blast):
    history = historian.enrich(blast)
    for n in history.nodes:
        assert 0.0 <= n.propensity <= 1.0


def test_high_incident_node_has_higher_propensity(historian, blast):
    history = historian.enrich(blast)
    by_id = {n.node_id: n for n in history.nodes}
    # session.py (3 incidents, recent) should outrank users.py (0 incidents)
    if "auth/session.py" in by_id and "api/users.py" in by_id:
        assert by_id["auth/session.py"].propensity > by_id["api/users.py"].propensity


def test_enrich_annotates_blast_nodes(historian, blast):
    historian.enrich(blast)
    annotated = {n.id: n for n in blast.nodes}
    if "auth/tokens.py" in annotated:
        assert annotated["auth/tokens.py"].incident_propensity >= 0.0


def test_flagged_returns_only_above_threshold(historian, blast):
    history = historian.enrich(blast)
    flagged = historian.flagged(history, threshold=0.4)
    assert all(n.propensity >= 0.4 for n in flagged)


def test_recency_increases_propensity(historian):
    from agents.models import HistoryResult, NodeHistory

    recent = NodeHistory(node_id="a", incident_count=2, pipeline_failures=2, last_incident_days_ago=5)
    old = NodeHistory(node_id="b", incident_count=2, pipeline_failures=2, last_incident_days_ago=170)
    h = historian._compute_propensity(HistoryResult(nodes=[recent, old]))
    a, b = {n.node_id: n for n in h.nodes}["a"], {n.node_id: n for n in h.nodes}["b"]
    assert a.propensity > b.propensity


def test_zero_incident_node_low_propensity(historian):
    from agents.models import HistoryResult, NodeHistory

    clean = NodeHistory(node_id="c", incident_count=0, pipeline_failures=0)
    h = historian._compute_propensity(HistoryResult(nodes=[clean]))
    assert h.nodes[0].propensity == 0.0


def test_empty_history_safe(historian):
    from agents.models import HistoryResult

    h = historian._compute_propensity(HistoryResult(nodes=[]))
    assert h.nodes == []

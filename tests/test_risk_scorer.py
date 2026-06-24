from agents.models import BlastRadius
from agents.risk_scorer import RiskScorer, _band


def test_score_in_range(risk):
    assert 0 <= risk.score <= 100


def test_band_thresholds():
    assert _band(10) == "low"
    assert _band(40) == "moderate"
    assert _band(65) == "high"
    assert _band(90) == "critical"


def test_score_is_deterministic(blast, history):
    a = RiskScorer().score(blast, history)
    b = RiskScorer().score(blast, history)
    assert a.score == b.score
    assert a.confidence == b.confidence


def test_factors_present_and_weighted(risk):
    names = {f.name for f in risk.factors}
    assert {"downstream_callers", "security_paths", "incident_propensity"} <= names
    for f in risk.factors:
        assert 0 <= f.normalized <= 1
        assert 0 <= f.weight <= 1


def test_contributions_sum_close_to_score(risk):
    total = sum(f.contribution for f in risk.factors)
    assert abs(total - risk.score) <= 1.5  # rounding tolerance


def test_security_path_raises_score(history):
    secure = BlastRadius(
        ground_zero=["auth/session.py"],
        nodes=[],
        edges=[],
        pipelines=[],
        teams=["Identity"],
        max_depth=1,
    )
    from agents.models import BlastNode, NodeKind

    secure.nodes = [
        BlastNode(id="auth/session.py", label="s", kind=NodeKind.file, distance=0, security_sensitive=True),
        BlastNode(id="auth/tokens.py", label="t", kind=NodeKind.file, distance=1, security_sensitive=True),
    ]
    plain = secure.model_copy(deep=True)
    for n in plain.nodes:
        n.id = n.id.replace("auth", "misc")
        n.security_sensitive = False
    plain.ground_zero = ["misc/session.py"]
    s_secure = RiskScorer().score(secure, history)
    s_plain = RiskScorer().score(plain, history)
    assert s_secure.score >= s_plain.score


def test_confidence_low_for_empty_blast(history):
    empty = BlastRadius(ground_zero=[], nodes=[], edges=[], pipelines=[], teams=[], max_depth=0)
    s = RiskScorer().score(empty, history)
    assert s.confidence <= 0.4


def test_reasoning_mentions_drivers(risk):
    assert "drivers" in risk.reasoning.lower()


def test_band_matches_score(risk):
    assert risk.band == _band(risk.score)

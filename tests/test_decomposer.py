from agents.models import MRDiff


def test_single_file_not_split(decomposer, single_diff, cartographer, historian):
    blast = cartographer.map_blast(single_diff)
    history = historian.enrich(blast)
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(single_diff, blast, risk, history)
    assert decomp.splits == []


def test_decomposition_reduces_worst_case_blast(decomposer, blast, history, demo_diff):
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    assert len(decomp.splits) >= 2
    assert decomp.projected_max_blast_size < decomp.original_blast_size
    assert decomp.improves is True


def test_reduction_pct_consistent(decomposer, blast, history, demo_diff):
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    expected = 100.0 * (decomp.original_blast_size - decomp.projected_max_blast_size) / decomp.original_blast_size
    assert abs(decomp.reduction_pct - expected) < 0.6


def test_splits_cover_all_changed_files(decomposer, blast, history, demo_diff):
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    covered = set()
    for s in decomp.splits:
        covered |= set(s.files)
    assert covered == set(demo_diff.changed_files)


def test_splits_are_disjoint(decomposer, blast, history, demo_diff):
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    seen = set()
    for s in decomp.splits:
        for f in s.files:
            assert f not in seen
            seen.add(f)


def test_high_risk_isolated_first(decomposer, blast, history, demo_diff):
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    # the security-critical token file should be isolated in its own (first) split
    first = decomp.splits[0]
    assert any("tokens" in f or "auth" in f for f in first.files)


def test_each_split_has_projected_metrics(decomposer, blast, history, demo_diff):
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    for s in decomp.splits:
        assert s.projected_blast_size >= 0
        assert 0 <= s.projected_risk <= 100
        assert s.rationale


def test_split_count_within_max(decomposer, blast, history, demo_diff):
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(demo_diff, blast, risk, history)
    assert len(decomp.splits) <= decomposer.max_splits


def test_tightly_coupled_files_not_forced_apart(decomposer, cartographer, historian):
    # two files that share almost all downstream → splitting can't help much
    diff = MRDiff(changed_files=["auth/session.py", "auth/middleware.py"])
    blast = cartographer.map_blast(diff)
    history = historian.enrich(blast)
    from agents.risk_scorer import RiskScorer

    risk = RiskScorer().score(blast, history)
    decomp = decomposer.propose(diff, blast, risk, history)
    # worst-case never exceeds the combined blast
    assert decomp.projected_max_blast_size <= decomp.original_blast_size

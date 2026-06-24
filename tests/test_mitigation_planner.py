from agents.mitigation_planner import MitigationPlanner


def test_owners_have_reasons(blast, risk, history):
    plan = MitigationPlanner().plan(blast, risk, history)
    assert plan.owners_to_review
    for o in plan.owners_to_review:
        assert o.reason
        assert o.owner.startswith("@")


def test_owners_deduped(blast, risk, history):
    plan = MitigationPlanner().plan(blast, risk, history)
    owners = [o.owner for o in plan.owners_to_review]
    assert len(owners) == len(set(owners))


def test_tests_suggested(blast, risk, history):
    plan = MitigationPlanner().plan(blast, risk, history)
    assert len(plan.tests_to_add) >= 1


def test_deploy_sequence_ordered_by_ring(blast, risk, history):
    plan = MitigationPlanner().plan(blast, risk, history)
    assert plan.deploy_sequence
    assert "ground zero" in plan.deploy_sequence[0]


def test_security_note_when_auth_touched(blast, risk, history):
    plan = MitigationPlanner().plan(blast, risk, history)
    joined = " ".join(plan.rollout_notes).lower()
    # demo blast touches billing/security-sensitive nodes
    assert "risk" in joined


def test_owner_count_capped(blast, risk, history):
    plan = MitigationPlanner().plan(blast, risk, history)
    assert len(plan.owners_to_review) <= 8

from agents.config import RiskWeights, Settings, get_settings


def test_settings_defaults_offline():
    s = Settings()
    assert s.orbit_transport == "local"
    assert s.blast_max_depth >= 1
    assert 0 < s.reviewer_confidence_threshold <= 1


def test_get_settings_is_cached():
    assert get_settings() is get_settings()


def test_risk_weights_normalize_to_one():
    w = RiskWeights().normalized()
    assert abs(sum(w.values()) - 1.0) < 1e-9
    assert all(0 <= v <= 1 for v in w.values())


def test_llm_disabled_without_key():
    s = Settings()
    assert s.llm_enabled is False


def test_carbon_factors_positive():
    s = Settings()
    assert s.carbon_gco2_per_ci_minute > 0
    assert s.carbon_avg_job_minutes > 0

from server.carbon import estimate_carbon


def test_carbon_scales_with_pipelines():
    a = estimate_carbon(1)
    b = estimate_carbon(4)
    assert b.grams_co2 > a.grams_co2
    assert b.pipelines == 4


def test_zero_pipelines_zero_carbon():
    e = estimate_carbon(0)
    assert e.grams_co2 == 0
    assert e.kg_co2 == 0


def test_kg_is_grams_over_1000():
    e = estimate_carbon(3)
    assert abs(e.kg_co2 - e.grams_co2 / 1000.0) < 1e-6


def test_methodology_documented():
    e = estimate_carbon(2)
    assert "gCO₂/min" in e.methodology
    assert "conservative" in e.methodology.lower()


def test_formula_matches_factors():
    e = estimate_carbon(5)
    expected = 5 * e.avg_job_minutes * e.gco2_per_minute
    assert abs(e.grams_co2 - round(expected, 2)) < 0.01

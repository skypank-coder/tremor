"""Carbon / cost estimate for CI re-runs triggered by a change.

[Impact]

A change that fans out to N pipelines forces N pipelines' worth of CI re-runs.
Catching an over-broad change pre-merge avoids that compute. We estimate the
footprint honestly and document the methodology rather than overclaiming.

    grams CO2 = pipelines x avg_job_minutes x gCO2_per_minute

Defaults (configurable in .env): avg_job_minutes=6, gCO2_per_minute=12. The
gCO2/min figure is a deliberately conservative, region-agnostic placeholder for
shared CI runners; tune `CARBON_GCO2_PER_CI_MINUTE` to your provider's grid factor.
"""

from __future__ import annotations

from agents.config import get_settings
from agents.models import CarbonEstimate


def estimate_carbon(pipeline_count: int) -> CarbonEstimate:
    s = get_settings()
    grams = pipeline_count * s.carbon_avg_job_minutes * s.carbon_gco2_per_ci_minute
    methodology = (
        f"grams CO₂ = {pipeline_count} pipeline(s) × {s.carbon_avg_job_minutes:g} avg "
        f"job-min × {s.carbon_gco2_per_ci_minute:g} gCO₂/min. The gCO₂/min factor is a "
        "conservative, region-agnostic placeholder for shared CI runners — set "
        "CARBON_GCO2_PER_CI_MINUTE to your grid factor for accuracy."
    )
    return CarbonEstimate(
        pipelines=pipeline_count,
        avg_job_minutes=s.carbon_avg_job_minutes,
        gco2_per_minute=s.carbon_gco2_per_ci_minute,
        grams_co2=round(grams, 2),
        kg_co2=round(grams / 1000.0, 4),
        methodology=methodology,
    )

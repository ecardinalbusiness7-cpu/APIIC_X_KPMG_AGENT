"""
Model 2: Source Availability Model (M2_SOURCE_AVAILABILITY)
Computes share = min(1, available_MLD / estate_demand_MLD) and remaining gap.
Reusable for water source capacity, power substation capacity, or plot availability.
"""

from typing import Any


def assess_source_availability(
    available_mld: float,
    estate_demand_mld: float,
    source_id: str = "",
    estate_id: str = "",
) -> dict[str, Any]:
    """Assess how much of estate demand can be met by a single source."""
    if estate_demand_mld <= 0:
        return {
            "model_id": "M2_SOURCE_AVAILABILITY",
            "source_id": source_id,
            "estate_id": estate_id,
            "available_MLD": round(float(available_mld), 2),
            "estate_demand_MLD": round(float(estate_demand_mld), 2),
            "share": 0.0,
            "share_pct": 0.0,
            "supplied_MLD": 0.0,
            "remaining_gap_MLD": 0.0,
            "formula": "estate_demand_MLD <= 0 -> share = 0",
        }

    avail = max(0.0, float(available_mld))
    demand = float(estate_demand_mld)
    share = min(1.0, avail / demand)
    supplied = min(avail, demand)
    gap = max(0.0, demand - supplied)

    return {
        "model_id": "M2_SOURCE_AVAILABILITY",
        "source_id": source_id,
        "estate_id": estate_id,
        "available_MLD": round(avail, 2),
        "estate_demand_MLD": round(demand, 2),
        "share": round(share, 4),
        "share_pct": round(share * 100.0, 1),
        "supplied_MLD": round(supplied, 2),
        "remaining_gap_MLD": round(gap, 2),
        "formula": f"min(1, {avail} / {demand}) = {round(share, 4)} ({round(supplied, 2)} MLD supplied, {round(gap, 2)} MLD gap)",
    }

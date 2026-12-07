"""
Model 6: Operating Cost (OPEX) Model (M6_OPERATING_COST)
Formula: flow_MLD * base_opex_per_MLD * distance_factor * elevation_factor
"""

from typing import Any
from models.config_loader import load_parameters


def compute_opex(
    flow_mld: float,
    distance_factor: float,
    elevation_factor: float,
    base_opex_per_mld: float | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Estimate annual operating expenditure (₹ Cr/yr)."""
    cfg = params or load_parameters()
    base = float(
        base_opex_per_mld
        if base_opex_per_mld is not None
        else cfg["opex"]["default_base_opex_cr_per_mld_yr"]
    )
    flow = float(flow_mld)
    df = float(distance_factor)
    ef = float(elevation_factor)
    opex = flow * base * df * ef

    return {
        "model_id": "M6_OPERATING_COST",
        "flow_MLD": round(flow, 2),
        "base_opex_per_MLD": round(base, 3),
        "distance_factor": df,
        "elevation_factor": ef,
        "opex_Cr_yr": round(opex, 1),
        "formula": f"{round(flow, 2)} MLD * ₹{round(base, 2)} Cr/MLD/yr * {df} * {ef} = ₹{round(opex, 1)} Cr/yr",
    }

"""
Model 5: Infrastructure Investment (CAPEX) Model (M5_INFRA_CAPEX)
Formula: length_km * pipeline_cost_cr_per_km * infrastructure_uplift_factor
Applied only where new infrastructure is required (existing_infra == 'N');
otherwise returns 0.0 and status "Existing infrastructure".
"""

from typing import Any
from models.config_loader import load_parameters


def compute_capex(
    distance_km: float,
    existing_infra: str | bool,
    pipeline_cost_cr_per_km: float | None = None,
    uplift_factor: float | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Estimate capital expenditure (₹ Cr) for conveyance and allied works."""
    cfg = params or load_parameters()
    rate = float(pipeline_cost_cr_per_km if pipeline_cost_cr_per_km is not None else cfg["capex"]["pipeline_cost_cr_per_km"])
    uplift = float(uplift_factor if uplift_factor is not None else cfg["capex"]["infrastructure_uplift_factor"])

    is_existing = (
        existing_infra is True
        or (isinstance(existing_infra, str) and existing_infra.strip().upper() in {"Y", "YES", "TRUE", "1"})
    )

    if is_existing:
        return {
            "model_id": "M5_INFRA_CAPEX",
            "distance_km": round(float(distance_km), 2),
            "existing_infra": True,
            "capex_Cr": 0.0,
            "status_label": "Existing infrastructure",
            "formula": "Existing infrastructure -> CAPEX = ₹0.0 Cr",
        }

    dist = float(distance_km)
    capex = dist * rate * uplift
    return {
        "model_id": "M5_INFRA_CAPEX",
        "distance_km": round(dist, 2),
        "existing_infra": False,
        "capex_Cr": round(capex, 1),
        "status_label": f"New pipeline ({round(dist, 1)} km)",
        "formula": f"{round(dist, 2)} km * ₹{rate} Cr/km * {uplift} = ₹{round(capex, 1)} Cr",
    }

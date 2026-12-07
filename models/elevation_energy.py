"""
Model 4: Elevation and Energy Model (M4_ELEVATION_ENERGY)
Assigns OPEX elevation/pumping factor based on elevation_diff_m from config/parameters.yaml:
- gravity drop (elevation_diff_m < 0): 0.75
- rise up to 100 m: 1.00
- rise 100 to 300 m: 1.15
- rise above 300 m: 1.30
"""

from typing import Any
from models.config_loader import load_parameters


def compute_elevation_factor(
    elevation_diff_m: float,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute pumping energy factor from elevation difference (m)."""
    cfg = params or load_parameters()
    elev_cfg = cfg["opex"]["elevation_factors"]
    elev = float(elevation_diff_m)

    if elev < 0:
        factor = float(elev_cfg["gravity_drop_factor"])
        regime = "gravity_drop"
    else:
        factor = float(elev_cfg["rise_brackets"][-1]["factor"])
        regime = "high_lift"
        for bracket in elev_cfg["rise_brackets"]:
            if elev <= float(bracket["max_m"]):
                factor = float(bracket["factor"])
                regime = f"rise_up_to_{int(bracket['max_m'])}m" if bracket["max_m"] < 9999 else "rise_above_300m"
                break

    return {
        "model_id": "M4_ELEVATION_ENERGY",
        "elevation_diff_m": round(elev, 2),
        "regime": regime,
        "elevation_factor": factor,
        "formula": f"elevation_diff_m={round(elev, 2)} m ({regime}) -> elevation_factor={factor}",
    }

"""
Model 1: Demand Forecasting Model (M1_DEMAND_FORECAST)
Deterministic lookup or scaling by estate, year, scenario, and optional growth-rate override.
"""

from typing import Any
import pandas as pd
from models.config_loader import load_parameters


def forecast_demand(
    demand_df: pd.DataFrame,
    estate_id: str,
    year: int = 2027,
    scenario: str = "BAU",
    growth_rate_override: float | None = None,
    demand_override_mld: float | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return forecasted demand (MLD) for an estate, year, and scenario."""
    cfg = params or load_parameters()
    base_year = 2027

    if demand_override_mld is not None:
        return {
            "model_id": "M1_DEMAND_FORECAST",
            "estate_id": estate_id,
            "year": year,
            "scenario": scenario,
            "demand_MLD": round(float(demand_override_mld), 2),
            "method": "official_override",
            "formula": f"Direct official override = {demand_override_mld} MLD",
            "data_status": cfg.get("data_status", "MOCK/ILLUSTRATIVE"),
        }

    match = demand_df[
        (demand_df["estate_id"] == estate_id)
        & (demand_df["year"] == int(year))
        & (demand_df["scenario"] == scenario)
    ]

    if not match.empty and growth_rate_override is None:
        val = float(match.iloc[0]["demand_MLD"])
        return {
            "model_id": "M1_DEMAND_FORECAST",
            "estate_id": estate_id,
            "year": int(year),
            "scenario": scenario,
            "demand_MLD": round(val, 2),
            "method": "dataset_lookup",
            "formula": f"Lookup demand.csv[{estate_id}, {year}, {scenario}] = {val} MLD",
            "data_status": str(match.iloc[0].get("data_status", "MOCK")),
        }

    # Scale from 2027 BAU if exact row missing or growth_rate_override provided
    base_row = demand_df[
        (demand_df["estate_id"] == estate_id)
        & (demand_df["year"] == base_year)
        & (demand_df["scenario"] == "BAU")
    ]
    if base_row.empty:
        raise ValueError(f"No baseline demand record found for estate_id={estate_id}")

    base_val = float(base_row.iloc[0]["demand_MLD"])
    rate = (
        float(growth_rate_override)
        if growth_rate_override is not None
        else float(cfg["demand_forecasting"]["default_annual_growth_rate"])
    )
    scen_mult = float(cfg["demand_forecasting"]["scenario_multipliers"].get(scenario, 1.0))
    years_delta = int(year) - base_year
    scaled = base_val * ((1.0 + rate) ** years_delta) * scen_mult

    return {
        "model_id": "M1_DEMAND_FORECAST",
        "estate_id": estate_id,
        "year": int(year),
        "scenario": scenario,
        "demand_MLD": round(scaled, 2),
        "method": "compounded_growth_scaling",
        "formula": f"{base_val} * (1 + {rate})^{years_delta} * {scen_mult} = {round(scaled, 2)} MLD",
        "data_status": cfg.get("data_status", "MOCK/ILLUSTRATIVE"),
    }

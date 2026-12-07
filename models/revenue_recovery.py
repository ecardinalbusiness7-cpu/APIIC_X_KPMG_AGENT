"""
Model 7: Revenue and Cost Recovery Model (M7_REVENUE_RECOVERY)
Formula: MLD * 1000 * 365 * tariff_per_kL * collection_efficiency / 1,00,00,000
Also computes cost_recovery_ratio = revenue / OPEX.
"""

from typing import Any
from models.config_loader import load_parameters


def compute_revenue_and_recovery(
    flow_mld: float,
    tariff_per_kl: float,
    collection_efficiency: float | None = None,
    opex_cr_yr: float | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute annual revenue (₹ Cr/yr) and OPEX cost recovery ratio."""
    cfg = params or load_parameters()
    rev_cfg = cfg["revenue"]

    eff = float(collection_efficiency if collection_efficiency is not None else rev_cfg["collection_efficiency"])
    days = int(rev_cfg["days_per_year"])
    kl_per_mld = int(rev_cfg["kl_per_mld"])
    rs_per_cr = int(rev_cfg["rs_per_crore"])

    flow = float(flow_mld)
    tariff = float(tariff_per_kl)
    revenue = (flow * kl_per_mld * days * tariff * eff) / rs_per_cr

    recovery_ratio = None
    if opex_cr_yr is not None and float(opex_cr_yr) > 0:
        recovery_ratio = round(revenue / float(opex_cr_yr), 2)

    return {
        "model_id": "M7_REVENUE_RECOVERY",
        "flow_MLD": round(flow, 2),
        "tariff_Rs_per_kL": round(tariff, 2),
        "collection_efficiency": round(eff, 3),
        "revenue_Cr_yr": round(revenue, 2),
        "opex_Cr_yr": round(float(opex_cr_yr), 2) if opex_cr_yr is not None else None,
        "cost_recovery_ratio": recovery_ratio,
        "formula": f"({round(flow, 2)} * {kl_per_mld} * {days} * ₹{round(tariff, 2)} * {round(eff, 2)}) / {rs_per_cr:,} = ₹{round(revenue, 2)} Cr/yr",
    }

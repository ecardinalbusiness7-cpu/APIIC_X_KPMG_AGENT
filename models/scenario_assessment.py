"""
Model 9: Scenario Assessment and Ranking Model (M9_SCENARIO_ASSESSMENT)
Scores and ranks alternative water supply scenarios against 6 configurable criteria:
1. financial_viability_and_cost_recovery
2. capex_and_opex_efficiency
3. source_availability_and_reliability
4. infrastructure_and_operational_feasibility
5. freshwater_dependence_reduction
6. long_term_sustainability
"""

from typing import Any
import pandas as pd
from models.config_loader import load_weights


def _parse_breakeven_mid(val: Any) -> float:
    s = str(val).strip().lower()
    if s in {"n.a.", "na", "none", ""}:
        return 0.0  # Baseline existing infra has no new capex payback
    if "unviable" in s:
        return 99.0
    if "-" in s:
        parts = s.replace("yrs", "").replace("yr", "").strip().split("-")
        try:
            return (float(parts[0]) + float(parts[1])) / 2.0
        except ValueError:
            return 15.0
    try:
        return float(s.replace("yrs", "").replace("yr", "").strip())
    except ValueError:
        return 15.0


def _min_max_norm(values: list[float], higher_is_better: bool = True) -> list[float]:
    if not values:
        return []
    mn, mx = min(values), max(values)
    if abs(mx - mn) < 1e-9:
        return [0.75 for _ in values]
    if higher_is_better:
        return [(v - mn) / (mx - mn) for v in values]
    return [(mx - v) / (mx - mn) for v in values]


def assess_and_rank_scenarios(
    scenarios_df: pd.DataFrame,
    weights_override: dict[str, float] | None = None,
    reuse_tariff_rs_per_kl: float | None = None,
    baseline_reuse_tariff: float = 96.0,
) -> dict[str, Any]:
    """Score and rank scenarios using normalized multi-criteria weighted scoring."""
    w_cfg = load_weights()
    raw_weights = dict(w_cfg["criteria_weights"])
    if weights_override:
        for k, v in weights_override.items():
            if k in raw_weights:
                raw_weights[k] = max(0.0, float(v))

    total_w = sum(raw_weights.values()) or 1.0
    weights = {k: round(v / total_w, 4) for k, v in raw_weights.items()}

    df = scenarios_df.copy()

    # Optional dynamic tariff sensitivity adjustment for reuse-dependent scenarios
    if reuse_tariff_rs_per_kl is not None and abs(float(reuse_tariff_rs_per_kl) - baseline_reuse_tariff) > 1e-6:
        delta_ratio = (float(reuse_tariff_rs_per_kl) - baseline_reuse_tariff) / baseline_reuse_tariff
        for idx, row in df.iterrows():
            sname = str(row["scenario"]).lower()
            if "stp" in sname or "cetp" in sname:
                # Approx 40% of scenario revenue comes from reuse tariff
                adj_rev = float(row["net_revenue_Cr_yr"]) * (1.0 + 0.45 * delta_ratio)
                df.at[idx, "net_revenue_Cr_yr"] = round(max(0.0, adj_rev), 1)

    # Extract raw metrics for normalization
    net_revs = [float(r["net_revenue_Cr_yr"]) for _, r in df.iterrows()]
    opexs = [float(r["opex_Cr_yr"]) for _, r in df.iterrows()]
    capexs = [float(r["capex_Cr"]) for _, r in df.iterrows()]
    freshwaters = [float(r["freshwater_use_MLD"]) for _, r in df.iterrows()]
    breakevens = [_parse_breakeven_mid(r["breakeven_yrs"]) for _, r in df.iterrows()]

    # Annualized total cost = CAPEX / 15 yrs + OPEX
    ann_costs = [c / 15.0 + o for c, o in zip(capexs, opexs)]
    # Net financial surplus = net_revenue - opex (or recovery ratio)
    net_margins = [
        (rev / o if o > 0 else 1.0) - (0.5 if be >= 50 else 0.0)
        for rev, o, be in zip(net_revs, opexs, breakevens)
    ]

    fin_scores = _min_max_norm(net_margins, higher_is_better=True)
    cost_scores = _min_max_norm(ann_costs, higher_is_better=False)
    fresh_scores = _min_max_norm(freshwaters, higher_is_better=False)

    ranked = []
    for i, (_, r) in enumerate(df.iterrows()):
        c_scores = {
            "financial_viability_and_cost_recovery": round(fin_scores[i], 3),
            "capex_and_opex_efficiency": round(cost_scores[i], 3),
            "source_availability_and_reliability": round(float(r.get("reliability_score", 0.75)), 3),
            "infrastructure_and_operational_feasibility": round(float(r.get("feasibility_score", 0.75)), 3),
            "freshwater_dependence_reduction": round(fresh_scores[i], 3),
            "long_term_sustainability": round(float(r.get("sustainability_score", 0.75)), 3),
        }
        weighted_score = sum(c_scores[k] * weights[k] for k in weights) * 100.0
        # Penalize explicitly unviable scenarios
        is_unviable = "unviable" in str(r["breakeven_yrs"]).lower()
        if is_unviable:
            weighted_score *= 0.65

        ranked.append(
            {
                "scenario_id": str(r["scenario_id"]),
                "scenario": str(r["scenario"]),
                "capex_Cr": float(r["capex_Cr"]),
                "opex_Cr_yr": float(r["opex_Cr_yr"]),
                "net_revenue_Cr_yr": float(r["net_revenue_Cr_yr"]),
                "breakeven_yrs": str(r["breakeven_yrs"]),
                "freshwater_use_MLD": float(r["freshwater_use_MLD"]),
                "notes": str(r["notes"]),
                "criteria_scores": c_scores,
                "total_score": round(weighted_score, 2),
                "viable": not is_unviable,
            }
        )

    ranked.sort(key=lambda x: x["total_score"], reverse=True)
    for idx, item in enumerate(ranked, start=1):
        item["rank"] = idx

    top = ranked[0] if ranked else None
    preferred_reason = ""
    if top:
        preferred_reason = (
            f"{top['scenario']} ranks #1 with a score of {top['total_score']}/100, "
            f"balancing ₹{top['capex_Cr']} Cr CAPEX, ₹{top['opex_Cr_yr']} Cr/yr OPEX, "
            f"and ₹{top['net_revenue_Cr_yr']} Cr/yr net revenue (break-even: {top['breakeven_yrs']})."
        )

    return {
        "model_id": "M9_SCENARIO_ASSESSMENT",
        "weights_used": weights,
        "ranked_scenarios": ranked,
        "preferred_option": top["scenario"] if top else None,
        "preferred_reason": preferred_reason,
    }

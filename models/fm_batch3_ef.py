"""Batch 3: Category E (Budgeting & Cash Flow: FM-056 to FM-065) and Category F (Risk & Sensitivity: FM-066 to FM-077)."""

from __future__ import annotations

import math
import random
from typing import Any
from models.fm_core import (
    assumptions_note,
    check_required,
    missing_response,
    npv_calc,
    register_model,
    safe_div,
)

CAT_E = "E. Budgeting and Cash Flow"
CAT_F = "F. Risk and Sensitivity"


# === Category E: Budgeting and Cash Flow (FM-056 to FM-065) ===

@register_model(
    "FM-056", "Annual Cash Flow Projection", CAT_E, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    ["capex_cr", "annual_revenue_cr", "annual_opex_cr"],
    "Net CF_t = Escalated Revenue - Escalated OPEX - Debt Service - Tax",
    ["cashflows_cr", "avg_annual_cf_cr"], ["project_life_years", "tariff_escalation_rate", "opex_escalation_rate", "corporate_tax_rate"],
)
def fm_056(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_revenue_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-056", miss)
    capex = float(inputs["capex_cr"])
    rev0 = float(inputs["annual_revenue_cr"])
    opex0 = float(inputs["annual_opex_cr"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    re = float(inputs.get("tariff_escalation_rate") if inputs.get("tariff_escalation_rate") is not None else defaults["tariff_escalation_rate"])
    oe = float(inputs.get("opex_escalation_rate") if inputs.get("opex_escalation_rate") is not None else defaults["opex_escalation_rate"])
    tx = float(inputs.get("corporate_tax_rate") if inputs.get("corporate_tax_rate") is not None else defaults["corporate_tax_rate"])
    ds = float(inputs.get("annual_debt_service_cr") or 0.0)
    ds_yrs = int(inputs.get("loan_tenure_years") or defaults["loan_tenure_years"])
    dep = capex / max(1, n)
    cfs = [-round(capex, 2)]
    for t in range(1, n + 1):
        ebitda = rev0 * ((1 + re) ** (t - 1)) - opex0 * ((1 + oe) ** (t - 1))
        ebt = max(0.0, ebitda - dep)
        tax = ebt * tx
        debt_pmt = ds if t <= ds_yrs else 0.0
        cfs.append(round(ebitda - tax - debt_pmt, 2))
    return {
        "model_id": "FM-056", "status": "ok",
        "cashflows_cr": cfs,
        "avg_annual_cf_cr": round(sum(cfs[1:]) / max(1, len(cfs[1:])), 2),
        "assumptions_used": assumptions_note(["project_life_years", "tariff_escalation_rate", "opex_escalation_rate", "corporate_tax_rate"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-057", "Cumulative Cash Flow and Peak Funding Need", CAT_E, "Basic",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Financial",
    ["cashflows_cr"],
    "Peak Funding Need = abs(min(Cumulative Cash Flow_t))",
    ["cumulative_cashflows_cr", "peak_funding_need_cr", "ending_cash_cr"], [],
)
def fm_057(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["cashflows_cr"])
    if miss:
        return missing_response("FM-057", miss)
    cum = []
    running = 0.0
    for cf in inputs["cashflows_cr"]:
        running += float(cf)
        cum.append(round(running, 2))
    min_cum = min(cum) if cum else 0.0
    return {
        "model_id": "FM-057", "status": "ok",
        "cumulative_cashflows_cr": cum,
        "peak_funding_need_cr": round(abs(min(0.0, min_cum)), 2),
        "ending_cash_cr": cum[-1] if cum else 0.0,
        "assumptions_used": {},
    }


@register_model(
    "FM-058", "Working Capital Requirement", CAT_E, "Basic",
    ["Financial Modelling and Planning", "Operational Efficiency"], "Financial",
    ["annual_opex_cr"],
    "Working Capital = Annual OPEX * (Working Capital Days / 365)",
    ["working_capital_cr"], ["working_capital_days"],
)
def fm_058(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_opex_cr"])
    if miss:
        return missing_response("FM-058", miss)
    days = float(inputs.get("working_capital_days") if inputs.get("working_capital_days") is not None else defaults["working_capital_days"])
    wc = float(inputs["annual_opex_cr"]) * (days / 365.0)
    return {
        "model_id": "FM-058", "status": "ok",
        "working_capital_cr": round(wc, 2),
        "assumptions_used": assumptions_note(["working_capital_days"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-059", "Phased CAPEX Schedule", CAT_E, "Basic",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["total_capex_cr", "phase_weights_pct"],
    "Annual CAPEX Drawdown_t = Total CAPEX * Phase Weight%_t / 100",
    ["phased_capex_cr"], [],
)
def fm_059(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["total_capex_cr", "phase_weights_pct"])
    if miss:
        return missing_response("FM-059", miss)
    capex = float(inputs["total_capex_cr"])
    weights = [float(w) for w in inputs["phase_weights_pct"]]
    total_w = sum(weights) or 100.0
    sched = [round(capex * (w / total_w), 2) for w in weights]
    return {"model_id": "FM-059", "status": "ok", "phased_capex_cr": sched, "assumptions_used": {}}


@register_model(
    "FM-060", "Budget vs Actual Variance", CAT_E, "Basic",
    ["Performance Monitoring", "Cost Optimization"], "Financial",
    ["budget_cr", "actual_cr"],
    "Variance = Actual - Budget; Variance% = (Variance / Budget) * 100",
    ["variance_cr", "variance_pct", "over_budget"], [],
)
def fm_060(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["budget_cr", "actual_cr"])
    if miss:
        return missing_response("FM-060", miss)
    b, a = float(inputs["budget_cr"]), float(inputs["actual_cr"])
    var = a - b
    pct = safe_div(var * 100.0, b, 0.0)
    return {"model_id": "FM-060", "status": "ok", "variance_cr": round(var, 2), "variance_pct": round(pct or 0.0, 2), "over_budget": var > 0, "assumptions_used": {}}


@register_model(
    "FM-061", "Cost Overrun Forecast", CAT_E, "Intermediate",
    ["Performance Monitoring", "Cost Optimization"], "Predictive",
    ["approved_budget_cr", "spent_to_date_cr", "pct_physical_complete"],
    "Earned-Value EAC = Approved Budget / (Physical% / (Spent / Budget))",
    ["forecast_total_cost_cr", "projected_overrun_cr"], [],
)
def fm_061(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["approved_budget_cr", "spent_to_date_cr", "pct_physical_complete"])
    if miss:
        return missing_response("FM-061", miss)
    bac, ac, pct = float(inputs["approved_budget_cr"]), float(inputs["spent_to_date_cr"]), float(inputs["pct_physical_complete"])
    ev = bac * (pct / 100.0)
    cpi = safe_div(ev, ac)
    if cpi is None or cpi <= 0:
        return {"model_id": "FM-061", "status": "error", "message": "Earned value and spend must be positive.", "assumptions_used": {}}
    eac = bac / cpi
    return {"model_id": "FM-061", "status": "ok", "forecast_total_cost_cr": round(eac, 2), "projected_overrun_cr": round(eac - bac, 2), "assumptions_used": {}}


@register_model(
    "FM-062", "Contingency Estimate", CAT_E, "Basic",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["base_capex_cr"],
    "Contingency = Base CAPEX * Contingency%",
    ["contingency_cr", "total_capex_with_contingency_cr"], ["contingency_pct"],
)
def fm_062(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["base_capex_cr"])
    if miss:
        return missing_response("FM-062", miss)
    pct = float(inputs.get("contingency_pct") if inputs.get("contingency_pct") is not None else defaults["contingency_pct"])
    base = float(inputs["base_capex_cr"])
    cont = base * pct
    return {
        "model_id": "FM-062", "status": "ok",
        "contingency_cr": round(cont, 2),
        "total_capex_with_contingency_cr": round(base + cont, 2),
        "assumptions_used": assumptions_note(["contingency_pct"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-063", "Straight-line Depreciation", CAT_E, "Basic",
    ["Financial Modelling and Planning"], "Financial",
    ["asset_cost_cr"],
    "Annual SLM = (Asset Cost - Salvage) / Useful Life",
    ["annual_depreciation_cr"], ["project_life_years"],
)
def fm_063(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["asset_cost_cr"])
    if miss:
        return missing_response("FM-063", miss)
    cost = float(inputs["asset_cost_cr"])
    salv = float(inputs.get("salvage_cr") or 0.0)
    life = int(inputs.get("project_life_years") or defaults["project_life_years"])
    dep = (cost - salv) / max(1, life)
    return {"model_id": "FM-063", "status": "ok", "annual_depreciation_cr": round(dep, 2), "assumptions_used": assumptions_note(["project_life_years"], defaults, inputs, status_tag)}


@register_model(
    "FM-064", "Written-down-value Depreciation", CAT_E, "Basic",
    ["Financial Modelling and Planning"], "Financial",
    ["asset_cost_cr", "years"],
    "WDV_t = Opening * Rate; Closing = Opening - WDV_t",
    ["schedule", "ending_book_value_cr"], ["depreciation_rate_wdv"],
)
def fm_064(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["asset_cost_cr", "years"])
    if miss:
        return missing_response("FM-064", miss)
    bal = float(inputs["asset_cost_cr"])
    n = int(inputs["years"])
    r = float(inputs.get("depreciation_rate_wdv") if inputs.get("depreciation_rate_wdv") is not None else defaults["depreciation_rate_wdv"])
    sched = []
    for yr in range(1, n + 1):
        dep = bal * r
        bal = max(0.0, bal - dep)
        sched.append({"year": yr, "depreciation_cr": round(dep, 2), "closing_wdv_cr": round(bal, 2)})
    return {"model_id": "FM-064", "status": "ok", "schedule": sched, "ending_book_value_cr": round(bal, 2), "assumptions_used": assumptions_note(["depreciation_rate_wdv"], defaults, inputs, status_tag)}


@register_model(
    "FM-065", "Asset Replacement Reserve", CAT_E, "Intermediate",
    ["Financial Modelling and Planning", "Operational Efficiency"], "Financial",
    ["replacement_cost_cr", "useful_life_years"],
    "Annual Reserve = Replacement Cost * r / ((1 + r)^N - 1)",
    ["annual_reserve_cr"], ["discount_rate"],
)
def fm_065(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["replacement_cost_cr", "useful_life_years"])
    if miss:
        return missing_response("FM-065", miss)
    rc, n = float(inputs["replacement_cost_cr"]), int(inputs["useful_life_years"])
    r = float(inputs.get("reserve_yield") if inputs.get("reserve_yield") is not None else defaults["discount_rate"])
    ann = (rc * r) / (((1 + r) ** n) - 1) if r > 0 else rc / n
    return {"model_id": "FM-065", "status": "ok", "annual_reserve_cr": round(ann, 2), "assumptions_used": {"reserve_yield": f"{r} (default — {status_tag})"}}


# === Category F: Risk and Sensitivity (FM-066 to FM-077) ===

def _base_npv(capex: float, rev: float, opex: float, r: float, n: int) -> float:
    return -capex + sum((rev - opex) / ((1 + r) ** t) for t in range(1, n + 1))


@register_model(
    "FM-066", "Tornado Sensitivity", CAT_F, "Intermediate",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Financial",
    ["capex_cr", "annual_revenue_cr", "annual_opex_cr"],
    "Vary CAPEX, Revenue, and OPEX by +/-10% and rank NPV swing",
    ["base_npv_cr", "tornado_bars"], ["discount_rate", "project_life_years"],
)
def fm_066(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_revenue_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-066", miss)
    c, rev, opex = float(inputs["capex_cr"]), float(inputs["annual_revenue_cr"]), float(inputs["annual_opex_cr"])
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    shock = float(inputs.get("shock_pct") or 0.10)
    base = _base_npv(c, rev, opex, r, n)
    bars = [
        {"driver": "Tariff / Revenue", "low_npv_cr": round(_base_npv(c, rev * (1 - shock), opex, r, n), 2), "high_npv_cr": round(_base_npv(c, rev * (1 + shock), opex, r, n), 2)},
        {"driver": "CAPEX", "low_npv_cr": round(_base_npv(c * (1 + shock), rev, opex, r, n), 2), "high_npv_cr": round(_base_npv(c * (1 - shock), rev, opex, r, n), 2)},
        {"driver": "OPEX", "low_npv_cr": round(_base_npv(c, rev, opex * (1 + shock), r, n), 2), "high_npv_cr": round(_base_npv(c, rev, opex * (1 - shock), r, n), 2)},
    ]
    for b in bars:
        b["swing_cr"] = round(abs(b["high_npv_cr"] - b["low_npv_cr"]), 2)
    bars.sort(key=lambda x: x["swing_cr"], reverse=True)
    return {"model_id": "FM-066", "status": "ok", "base_npv_cr": round(base, 2), "tornado_bars": bars, "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag)}


@register_model(
    "FM-067", "Break-even Scenario Analysis", CAT_F, "Intermediate",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Financial",
    ["capex_cr", "annual_revenue_cr", "annual_opex_cr"],
    "Find minimum annual revenue and maximum CAPEX where NPV = 0",
    ["min_annual_revenue_for_npv0_cr", "max_capex_for_npv0_cr"], ["discount_rate", "project_life_years"],
)
def fm_067(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_revenue_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-067", miss)
    c, rev, opex = float(inputs["capex_cr"]), float(inputs["annual_revenue_cr"]), float(inputs["annual_opex_cr"])
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    pv_f = sum(1.0 / ((1 + r) ** t) for t in range(1, n + 1))
    min_rev = opex + (c / pv_f)
    max_c = (rev - opex) * pv_f
    return {
        "model_id": "FM-067", "status": "ok",
        "min_annual_revenue_for_npv0_cr": round(min_rev, 2),
        "max_capex_for_npv0_cr": round(max_c, 2),
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-068", "Monte Carlo Simulation of NPV", CAT_F, "Advanced",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Predictive",
    ["capex_cr", "annual_revenue_cr", "annual_opex_cr"],
    "Fixed-seed simulation sampling CAPEX, Revenue, and OPEX uncertainty to estimate P10/P50/P90 NPV",
    ["p10_npv_cr", "p50_npv_cr", "p90_npv_cr", "prob_positive_npv_pct"], ["discount_rate", "project_life_years", "monte_carlo_seed", "monte_carlo_trials"],
)
def fm_068(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_revenue_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-068", miss)
    c, rev, opex = float(inputs["capex_cr"]), float(inputs["annual_revenue_cr"]), float(inputs["annual_opex_cr"])
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    seed = int(inputs.get("monte_carlo_seed") if inputs.get("monte_carlo_seed") is not None else defaults["monte_carlo_seed"])
    trials = int(inputs.get("monte_carlo_trials") or defaults["monte_carlo_trials"])
    rng = random.Random(seed)
    pv_f = sum(1.0 / ((1 + r) ** t) for t in range(1, n + 1))
    npvs = []
    for _ in range(trials):
        c_sim = c * rng.gauss(1.0, 0.10)
        rev_sim = rev * rng.gauss(1.0, 0.12)
        opex_sim = opex * rng.gauss(1.0, 0.08)
        npvs.append(-c_sim + (rev_sim - opex_sim) * pv_f)
    npvs.sort()
    p10 = npvs[int(0.10 * trials)]
    p50 = npvs[int(0.50 * trials)]
    p90 = npvs[int(0.90 * trials)]
    prob_pos = sum(1 for x in npvs if x > 0) * 100.0 / max(1, trials)
    return {
        "model_id": "FM-068", "status": "ok",
        "p10_npv_cr": round(p10, 2),
        "p50_npv_cr": round(p50, 2),
        "p90_npv_cr": round(p90, 2),
        "prob_positive_npv_pct": round(prob_pos, 1),
        "seed_used": seed,
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years", "monte_carlo_seed", "monte_carlo_trials"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-069", "Probability-weighted NPV", CAT_F, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    ["scenarios"],
    "Expected NPV = sum(Probability_i * NPV_i)",
    ["expected_npv_cr"], [],
)
def fm_069(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["scenarios"])
    if miss:
        return missing_response("FM-069", miss)
    # scenarios: list of {"probability": float, "npv_cr": float}
    scens = inputs["scenarios"]
    exp_npv = sum(float(s["probability"]) * float(s["npv_cr"]) for s in scens)
    return {"model_id": "FM-069", "status": "ok", "expected_npv_cr": round(exp_npv, 2), "assumptions_used": {}}


@register_model(
    "FM-070", "Cash Flow at Risk", CAT_F, "Advanced",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Predictive",
    ["expected_annual_cf_cr", "cf_std_dev_cr"],
    "CFaR (95%) = Expected CF - 1.645 * StdDev",
    ["cfar_95_cr", "downside_risk_cr"], [],
)
def fm_070(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["expected_annual_cf_cr", "cf_std_dev_cr"])
    if miss:
        return missing_response("FM-070", miss)
    mu, sd = float(inputs["expected_annual_cf_cr"]), float(inputs["cf_std_dev_cr"])
    z = float(inputs.get("z_score") or 1.645)
    cfar = mu - z * sd
    return {"model_id": "FM-070", "status": "ok", "cfar_95_cr": round(cfar, 2), "downside_risk_cr": round(z * sd, 2), "assumptions_used": {"confidence_z": f"{z} (95% one-tailed)"}}


@register_model(
    "FM-071", "Payment Default Loss", CAT_F, "Basic",
    ["Revenue Augmentation", "Performance Monitoring"], "Predictive",
    ["annual_billed_cr", "default_probability_pct", "loss_given_default_pct"],
    "Expected Credit Loss = Billed * PD% * LGD%",
    ["expected_default_loss_cr"], [],
)
def fm_071(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_billed_cr", "default_probability_pct", "loss_given_default_pct"])
    if miss:
        return missing_response("FM-071", miss)
    ecl = float(inputs["annual_billed_cr"]) * (float(inputs["default_probability_pct"]) / 100.0) * (float(inputs["loss_given_default_pct"]) / 100.0)
    return {"model_id": "FM-071", "status": "ok", "expected_default_loss_cr": round(ecl, 2), "assumptions_used": {}}


@register_model(
    "FM-072", "Demand Shortfall Impact", CAT_F, "Intermediate",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Financial",
    ["baseline_revenue_cr", "shortfall_pct"],
    "Revenue Loss = Baseline Revenue * Shortfall%",
    ["adjusted_revenue_cr", "revenue_loss_cr"], [],
)
def fm_072(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["baseline_revenue_cr", "shortfall_pct"])
    if miss:
        return missing_response("FM-072", miss)
    rev = float(inputs["baseline_revenue_cr"])
    loss = rev * (float(inputs["shortfall_pct"]) / 100.0)
    return {"model_id": "FM-072", "status": "ok", "adjusted_revenue_cr": round(rev - loss, 2), "revenue_loss_cr": round(loss, 2), "assumptions_used": {}}


@register_model(
    "FM-073", "Interest Rate Shock", CAT_F, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    ["principal_cr", "shock_bps"],
    "Compare annual debt service at base loan rate vs base + shock bps",
    ["base_debt_service_cr", "shocked_debt_service_cr", "annual_increase_cr"], ["loan_interest_rate", "loan_tenure_years"],
)
def fm_073(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["principal_cr", "shock_bps"])
    if miss:
        return missing_response("FM-073", miss)
    p = float(inputs["principal_cr"])
    r0 = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    r1 = max(0.0, r0 + float(inputs["shock_bps"]) / 10000.0)
    n = int(inputs.get("loan_tenure_years") or defaults["loan_tenure_years"])
    pmt0 = (p * r0 * ((1 + r0) ** n)) / (((1 + r0) ** n) - 1) if r0 > 0 else p / n
    pmt1 = (p * r1 * ((1 + r1) ** n)) / (((1 + r1) ** n) - 1) if r1 > 0 else p / n
    return {
        "model_id": "FM-073", "status": "ok",
        "base_debt_service_cr": round(pmt0, 2),
        "shocked_debt_service_cr": round(pmt1, 2),
        "annual_increase_cr": round(pmt1 - pmt0, 2),
        "assumptions_used": assumptions_note(["loan_interest_rate", "loan_tenure_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-074", "Inflation Shock", CAT_F, "Intermediate",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["base_opex_cr", "shock_pct"],
    "Compare 10-yr PV of OPEX at base inflation vs base + shock%",
    ["base_pv_opex_cr", "shocked_pv_opex_cr", "pv_opex_increase_cr"], ["opex_escalation_rate", "discount_rate", "project_life_years"],
)
def fm_074(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["base_opex_cr", "shock_pct"])
    if miss:
        return missing_response("FM-074", miss)
    opex0 = float(inputs["base_opex_cr"])
    e0 = float(inputs.get("opex_escalation_rate") if inputs.get("opex_escalation_rate") is not None else defaults["opex_escalation_rate"])
    e1 = e0 + float(inputs["shock_pct"]) / 100.0
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    pv0 = sum((opex0 * ((1 + e0) ** (t - 1))) / ((1 + r) ** t) for t in range(1, n + 1))
    pv1 = sum((opex0 * ((1 + e1) ** (t - 1))) / ((1 + r) ** t) for t in range(1, n + 1))
    return {
        "model_id": "FM-074", "status": "ok",
        "base_pv_opex_cr": round(pv0, 2),
        "shocked_pv_opex_cr": round(pv1, 2),
        "pv_opex_increase_cr": round(pv1 - pv0, 2),
        "assumptions_used": assumptions_note(["opex_escalation_rate", "discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-075", "Tariff Change Impact", CAT_F, "Intermediate",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Financial",
    ["capex_cr", "annual_revenue_cr", "annual_opex_cr", "tariff_change_pct"],
    "Recalculate annual revenue, cost recovery ratio, payback, and NPV under tariff change%",
    ["new_annual_revenue_cr", "new_cost_recovery_ratio", "new_payback_years", "new_npv_cr", "npv_delta_cr"], ["discount_rate", "project_life_years"],
)
def fm_075(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_revenue_cr", "annual_opex_cr", "tariff_change_pct"])
    if miss:
        return missing_response("FM-075", miss)
    c, rev, opex = float(inputs["capex_cr"]), float(inputs["annual_revenue_cr"]), float(inputs["annual_opex_cr"])
    chg = float(inputs["tariff_change_pct"]) / 100.0
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    new_rev = rev * (1.0 + chg)
    new_net = new_rev - opex
    base_npv = _base_npv(c, rev, opex, r, n)
    new_npv = _base_npv(c, new_rev, opex, r, n)
    rec_ratio = safe_div(new_rev, opex, 0.0)
    payback = safe_div(c, new_net) if new_net > 0 else None
    return {
        "model_id": "FM-075", "status": "ok",
        "new_annual_revenue_cr": round(new_rev, 2),
        "new_cost_recovery_ratio": round(rec_ratio or 0.0, 2),
        "new_payback_years": round(payback, 2) if payback is not None else None,
        "new_npv_cr": round(new_npv, 2),
        "npv_delta_cr": round(new_npv - base_npv, 2),
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-076", "Cost of Project Delay", CAT_F, "Intermediate",
    ["Performance Monitoring", "Cost Optimization"], "Financial",
    ["capex_cr", "annual_net_cf_cr", "delay_years"],
    "Delay Cost = NPV(On-time) - NPV(Delayed) + CAPEX Escalation",
    ["npv_loss_cr", "escalated_capex_cr"], ["discount_rate", "inflation_rate", "project_life_years"],
)
def fm_076(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_net_cf_cr", "delay_years"])
    if miss:
        return missing_response("FM-076", miss)
    c, cf, d_yrs = float(inputs["capex_cr"]), float(inputs["annual_net_cf_cr"]), int(inputs["delay_years"])
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    inf = float(inputs.get("inflation_rate") if inputs.get("inflation_rate") is not None else defaults["inflation_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    npv_ontime = -c + sum(cf / ((1 + r) ** t) for t in range(1, n + 1))
    esc_c = c * ((1 + inf) ** d_yrs)
    npv_delayed = -(esc_c / ((1 + r) ** d_yrs)) + sum(cf / ((1 + r) ** (t + d_yrs)) for t in range(1, n + 1))
    return {
        "model_id": "FM-076", "status": "ok",
        "npv_loss_cr": round(npv_ontime - npv_delayed, 2),
        "escalated_capex_cr": round(esc_c, 2),
        "assumptions_used": assumptions_note(["discount_rate", "inflation_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-077", "Power Tariff Change Impact", CAT_F, "Basic",
    ["Cost Optimization", "Operational Efficiency"], "Financial",
    ["annual_energy_kwh", "old_power_tariff_rs", "new_power_tariff_rs"],
    "OPEX Delta (Rs Cr/yr) = Annual kWh * (New Tariff - Old Tariff) / 1e7",
    ["annual_opex_delta_cr_yr"], [],
)
def fm_077(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_energy_kwh", "old_power_tariff_rs", "new_power_tariff_rs"])
    if miss:
        return missing_response("FM-077", miss)
    delta = float(inputs["annual_energy_kwh"]) * (float(inputs["new_power_tariff_rs"]) - float(inputs["old_power_tariff_rs"])) / 1e7
    return {"model_id": "FM-077", "status": "ok", "annual_opex_delta_cr_yr": round(delta, 2), "assumptions_used": {}}

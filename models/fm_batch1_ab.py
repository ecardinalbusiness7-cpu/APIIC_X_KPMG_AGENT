"""Batch 1: Category A (Basic Cost & Revenue: FM-001 to FM-015) and Category B (Project Appraisal & TVM: FM-016 to FM-030)."""

from __future__ import annotations

import math
from typing import Any
from models.fm_core import (
    assumptions_note,
    check_required,
    irr_calc,
    missing_response,
    npv_calc,
    register_model,
    safe_div,
)

CAT_A = "A. Basic Cost and Revenue"
CAT_B = "B. Project Appraisal and Time Value of Money"


# === Category A: Basic Cost and Revenue (FM-001 to FM-015) ===

@register_model(
    "FM-001", "Unit Cost of Supply (Rs/kL)", CAT_A, "Basic",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["annual_opex_cr", "annual_volume_mld"],
    "Unit Cost (Rs/kL) = (Annual OPEX in Rs Cr * 1e7) / (Volume MLD * 1000 * 365)",
    ["unit_cost_rs_per_kl", "annual_volume_kl"], [],
)
def fm_001(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_opex_cr", "annual_volume_mld"])
    if miss:
        return missing_response("FM-001", miss)
    opex_cr = float(inputs["annual_opex_cr"])
    mld = float(inputs["annual_volume_mld"])
    vol_kl = mld * 1000.0 * 365.0
    unit_cost = safe_div(opex_cr * 1e7, vol_kl)
    if unit_cost is None:
        return {"model_id": "FM-001", "status": "error", "message": "Annual volume must be positive.", "assumptions_used": {}}
    return {
        "model_id": "FM-001", "status": "ok",
        "unit_cost_rs_per_kl": round(unit_cost, 2),
        "annual_volume_kl": round(vol_kl, 2),
        "assumptions_used": {"days_per_year": "365 (standard annualisation)"},
    }


@register_model(
    "FM-002", "Capital Cost per MLD of Capacity", CAT_A, "Basic",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["capex_cr", "capacity_mld"],
    "CAPEX per MLD (Rs Cr/MLD) = Total CAPEX (Rs Cr) / Capacity (MLD)",
    ["capex_per_mld_cr"], [],
)
def fm_002(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "capacity_mld"])
    if miss:
        return missing_response("FM-002", miss)
    val = safe_div(float(inputs["capex_cr"]), float(inputs["capacity_mld"]))
    if val is None:
        return {"model_id": "FM-002", "status": "error", "message": "Capacity must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-002", "status": "ok", "capex_per_mld_cr": round(val, 2), "assumptions_used": {}}


@register_model(
    "FM-003", "Annual Revenue per Estate", CAT_A, "Basic",
    ["Revenue Augmentation", "Performance Monitoring"], "Financial",
    ["volume_mld", "tariff_rs_per_kl"],
    "Annual Revenue (Rs Cr) = Volume (MLD) * 1000 * 365 * Tariff (Rs/kL) * Collection Efficiency / 1e7",
    ["annual_revenue_cr", "gross_billed_cr"], ["collection_efficiency"],
)
def fm_003(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["volume_mld", "tariff_rs_per_kl"])
    if miss:
        return missing_response("FM-003", miss)
    ce = float(inputs.get("collection_efficiency") if inputs.get("collection_efficiency") is not None else 0.80)
    gross = float(inputs["volume_mld"]) * 1000.0 * 365.0 * float(inputs["tariff_rs_per_kl"]) / 1e7
    net_rev = gross * ce
    return {
        "model_id": "FM-003", "status": "ok",
        "gross_billed_cr": round(gross, 2),
        "annual_revenue_cr": round(net_rev, 2),
        "assumptions_used": {"collection_efficiency": f"{ce} ({'user/dataset input' if inputs.get('collection_efficiency') is not None else 'default — ' + status_tag})"},
    }


@register_model(
    "FM-004", "Revenue per Hectare of Allotted Land", CAT_A, "Basic",
    ["Revenue Augmentation", "Business Development"], "Financial",
    ["annual_revenue_cr", "allotted_hectares"],
    "Revenue per Hectare (Rs Lakh/ha) = (Annual Revenue Rs Cr * 100) / Allotted Hectares",
    ["revenue_lakh_per_hectare"], [],
)
def fm_004(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_revenue_cr", "allotted_hectares"])
    if miss:
        return missing_response("FM-004", miss)
    val = safe_div(float(inputs["annual_revenue_cr"]) * 100.0, float(inputs["allotted_hectares"]))
    if val is None:
        return {"model_id": "FM-004", "status": "error", "message": "Allotted hectares must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-004", "status": "ok", "revenue_lakh_per_hectare": round(val, 2), "assumptions_used": {}}


@register_model(
    "FM-005", "Operating Margin", CAT_A, "Basic",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Financial",
    ["annual_revenue_cr", "annual_opex_cr"],
    "Operating Margin (%) = ((Revenue - OPEX) / Revenue) * 100",
    ["operating_surplus_cr", "operating_margin_pct"], [],
)
def fm_005(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_revenue_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-005", miss)
    rev = float(inputs["annual_revenue_cr"])
    opex = float(inputs["annual_opex_cr"])
    surplus = rev - opex
    margin = safe_div(surplus, rev)
    return {
        "model_id": "FM-005", "status": "ok",
        "operating_surplus_cr": round(surplus, 2),
        "operating_margin_pct": round(margin * 100.0, 2) if margin is not None else None,
        "assumptions_used": {},
    }


@register_model(
    "FM-006", "Break-even Volume", CAT_A, "Basic",
    ["Financial Modelling and Planning", "Revenue Augmentation"], "Financial",
    ["fixed_cost_cr_yr", "tariff_rs_per_kl", "variable_cost_rs_per_kl"],
    "Break-even Volume (kL/yr) = (Fixed Cost Rs Cr * 1e7) / (Tariff - Variable Cost)",
    ["breakeven_volume_kl_yr", "breakeven_mld"], [],
)
def fm_006(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["fixed_cost_cr_yr", "tariff_rs_per_kl", "variable_cost_rs_per_kl"])
    if miss:
        return missing_response("FM-006", miss)
    contrib = float(inputs["tariff_rs_per_kl"]) - float(inputs["variable_cost_rs_per_kl"])
    if contrib <= 0:
        return {"model_id": "FM-006", "status": "error", "message": "Tariff must exceed variable cost per kL.", "assumptions_used": {}}
    vol_kl = (float(inputs["fixed_cost_cr_yr"]) * 1e7) / contrib
    return {
        "model_id": "FM-006", "status": "ok",
        "breakeven_volume_kl_yr": round(vol_kl, 2),
        "breakeven_mld": round(vol_kl / 365000.0, 2),
        "assumptions_used": {},
    }


@register_model(
    "FM-007", "Break-even Tariff", CAT_A, "Basic",
    ["Financial Modelling and Planning", "Revenue Augmentation"], "Financial",
    ["annual_opex_cr", "annual_volume_mld"],
    "Break-even Tariff (Rs/kL) = ((OPEX + Annualised CAPEX) * 1e7) / (Volume MLD * 365000 * Collection Efficiency)",
    ["breakeven_tariff_rs_per_kl"], ["collection_efficiency"],
)
def fm_007(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_opex_cr", "annual_volume_mld"])
    if miss:
        return missing_response("FM-007", miss)
    opex = float(inputs["annual_opex_cr"])
    ann_capex = float(inputs.get("annualised_capex_cr") or 0.0)
    mld = float(inputs["annual_volume_mld"])
    ce = float(inputs.get("collection_efficiency") if inputs.get("collection_efficiency") is not None else 0.80)
    denom = mld * 365000.0 * ce
    tariff = safe_div((opex + ann_capex) * 1e7, denom)
    if tariff is None:
        return {"model_id": "FM-007", "status": "error", "message": "Volume and collection efficiency must be positive.", "assumptions_used": {}}
    return {
        "model_id": "FM-007", "status": "ok",
        "breakeven_tariff_rs_per_kl": round(tariff, 2),
        "assumptions_used": {"collection_efficiency": f"{ce} (default — {status_tag})"},
    }


@register_model(
    "FM-008", "Cost per Plot Developed", CAT_A, "Basic",
    ["Cost Optimization", "Business Development"], "Financial",
    ["total_dev_cost_cr", "developed_plots"],
    "Cost per Plot (Rs Lakh) = (Total Development Cost Rs Cr * 100) / Developed Plots",
    ["cost_per_plot_lakh"], [],
)
def fm_008(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["total_dev_cost_cr", "developed_plots"])
    if miss:
        return missing_response("FM-008", miss)
    val = safe_div(float(inputs["total_dev_cost_cr"]) * 100.0, float(inputs["developed_plots"]))
    if val is None:
        return {"model_id": "FM-008", "status": "error", "message": "Developed plots must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-008", "status": "ok", "cost_per_plot_lakh": round(val, 2), "assumptions_used": {}}


@register_model(
    "FM-009", "Cost per Kilometre of Pipeline", CAT_A, "Basic",
    ["Cost Optimization", "Operational Efficiency"], "Financial",
    ["pipeline_capex_cr", "distance_km"],
    "Cost per km (Rs Cr/km) = Pipeline CAPEX (Rs Cr) / Distance (km)",
    ["cost_per_km_cr"], [],
)
def fm_009(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["pipeline_capex_cr", "distance_km"])
    if miss:
        return missing_response("FM-009", miss)
    val = safe_div(float(inputs["pipeline_capex_cr"]), float(inputs["distance_km"]))
    if val is None:
        return {"model_id": "FM-009", "status": "error", "message": "Distance must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-009", "status": "ok", "cost_per_km_cr": round(val, 2), "assumptions_used": {}}


@register_model(
    "FM-010", "Energy Cost per kL Pumped", CAT_A, "Basic",
    ["Cost Optimization", "Operational Efficiency"], "Financial",
    ["kwh_per_kl", "power_tariff_rs_per_kwh"],
    "Energy Cost (Rs/kL) = Specific Energy (kWh/kL) * Power Tariff (Rs/kWh)",
    ["energy_cost_rs_per_kl"], [],
)
def fm_010(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["kwh_per_kl", "power_tariff_rs_per_kwh"])
    if miss:
        return missing_response("FM-010", miss)
    cost = float(inputs["kwh_per_kl"]) * float(inputs["power_tariff_rs_per_kwh"])
    return {"model_id": "FM-010", "status": "ok", "energy_cost_rs_per_kl": round(cost, 2), "assumptions_used": {}}


@register_model(
    "FM-011", "Value of Water Losses (Non-Revenue Water)", CAT_A, "Basic",
    ["Revenue Augmentation", "Operational Efficiency"], "Financial",
    ["supplied_mld", "nrw_pct", "tariff_rs_per_kl"],
    "Annual NRW Value (Rs Cr) = Supplied MLD * (NRW% / 100) * 365000 * Tariff / 1e7",
    ["lost_volume_mld", "annual_loss_value_cr"], [],
)
def fm_011(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["supplied_mld", "nrw_pct", "tariff_rs_per_kl"])
    if miss:
        return missing_response("FM-011", miss)
    lost_mld = float(inputs["supplied_mld"]) * (float(inputs["nrw_pct"]) / 100.0)
    loss_cr = lost_mld * 365000.0 * float(inputs["tariff_rs_per_kl"]) / 1e7
    return {
        "model_id": "FM-011", "status": "ok",
        "lost_volume_mld": round(lost_mld, 2),
        "annual_loss_value_cr": round(loss_cr, 2),
        "assumptions_used": {},
    }


@register_model(
    "FM-012", "Collection Efficiency Gap Value", CAT_A, "Basic",
    ["Revenue Augmentation", "Performance Monitoring"], "Financial",
    ["billed_cr_yr", "actual_collection_pct", "target_collection_pct"],
    "Gap Value (Rs Cr/yr) = Billed * (Target% - Actual%) / 100",
    ["collection_gap_cr_yr"], [],
)
def fm_012(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["billed_cr_yr", "actual_collection_pct", "target_collection_pct"])
    if miss:
        return missing_response("FM-012", miss)
    gap = float(inputs["billed_cr_yr"]) * (float(inputs["target_collection_pct"]) - float(inputs["actual_collection_pct"])) / 100.0
    return {"model_id": "FM-012", "status": "ok", "collection_gap_cr_yr": round(gap, 2), "assumptions_used": {}}


@register_model(
    "FM-013", "Arrears Ageing and Recovery Value", CAT_A, "Basic",
    ["Revenue Augmentation", "Performance Monitoring"], "Financial",
    ["arrears_0_90_cr", "arrears_91_180_cr", "arrears_over_180_cr"],
    "Expected Recovery = 90%*0-90d + 65%*91-180d + 35%*>180d",
    ["total_arrears_cr", "expected_recovery_cr"], [],
)
def fm_013(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["arrears_0_90_cr", "arrears_91_180_cr", "arrears_over_180_cr"])
    if miss:
        return missing_response("FM-013", miss)
    a1, a2, a3 = float(inputs["arrears_0_90_cr"]), float(inputs["arrears_91_180_cr"]), float(inputs["arrears_over_180_cr"])
    r1 = float(inputs.get("rec_0_90") or 0.90)
    r2 = float(inputs.get("rec_91_180") or 0.65)
    r3 = float(inputs.get("rec_over_180") or 0.35)
    total = a1 + a2 + a3
    rec = a1 * r1 + a2 * r2 + a3 * r3
    return {
        "model_id": "FM-013", "status": "ok",
        "total_arrears_cr": round(total, 2),
        "expected_recovery_cr": round(rec, 2),
        "assumptions_used": {"recovery_weights": f"{r1}/{r2}/{r3} (default — {status_tag})"},
    }


@register_model(
    "FM-014", "Vacant Plot Opportunity Cost", CAT_A, "Basic",
    ["Business Development", "Revenue Augmentation"], "Financial",
    ["vacant_acres", "annual_lease_or_utility_rev_lakh_per_acre"],
    "Opportunity Cost (Rs Cr/yr) = Vacant Acres * Annual Revenue per Acre (Lakh) / 100",
    ["annual_opportunity_cost_cr"], [],
)
def fm_014(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["vacant_acres", "annual_lease_or_utility_rev_lakh_per_acre"])
    if miss:
        return missing_response("FM-014", miss)
    opp = float(inputs["vacant_acres"]) * float(inputs["annual_lease_or_utility_rev_lakh_per_acre"]) / 100.0
    return {"model_id": "FM-014", "status": "ok", "annual_opportunity_cost_cr": round(opp, 2), "assumptions_used": {}}


@register_model(
    "FM-015", "Cost Share by Component", CAT_A, "Basic",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["components"],
    "Component Share (%) = (Component Cost / Total Cost) * 100",
    ["total_cost_cr", "component_shares_pct"], [],
)
def fm_015(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["components"])
    if miss:
        return missing_response("FM-015", miss)
    comps = inputs["components"]
    if not isinstance(comps, dict) or not comps:
        return {"model_id": "FM-015", "status": "error", "message": "components must be a non-empty dict.", "assumptions_used": {}}
    total = sum(float(v) for v in comps.values())
    if total == 0:
        return {"model_id": "FM-015", "status": "error", "message": "Total cost cannot be zero.", "assumptions_used": {}}
    shares = {k: round((float(v) / total) * 100.0, 2) for k, v in comps.items()}
    return {"model_id": "FM-015", "status": "ok", "total_cost_cr": round(total, 2), "component_shares_pct": shares, "assumptions_used": {}}


# === Category B: Project Appraisal and Time Value of Money (FM-016 to FM-030) ===

def _build_cashflows_from_inputs(inputs: dict[str, Any], defaults: dict[str, Any]) -> tuple[list[float], dict[str, str]] | None:
    if isinstance(inputs.get("cashflows"), list) and inputs["cashflows"]:
        return [float(x) for x in inputs["cashflows"]], {}
    if inputs.get("capex_cr") is not None and inputs.get("annual_net_cf_cr") is not None:
        life = int(inputs.get("project_life_years") or defaults["project_life_years"])
        cfs = [-float(inputs["capex_cr"])] + [float(inputs["annual_net_cf_cr"])] * life
        return cfs, {"project_life_years": f"{life} ({'user input' if inputs.get('project_life_years') else 'default — to be validated by APIIC'})"}
    return None


@register_model(
    "FM-016", "Net Present Value (NPV)", CAT_B, "Intermediate",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["cashflows_or_capex_and_annual_cf"],
    "NPV = sum(CF_t / (1 + r)^t for t = 0..N)",
    ["npv_cr", "viable"], ["discount_rate", "project_life_years"],
)
def fm_016(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    built = _build_cashflows_from_inputs(inputs, defaults)
    if built is None:
        return missing_response("FM-016", ["cashflows (or capex_cr and annual_net_cf_cr)"])
    cfs, extra_a = built
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    val = npv_calc(r, cfs)
    assump = assumptions_note(["discount_rate"], defaults, inputs, status_tag)
    assump.update(extra_a)
    return {"model_id": "FM-016", "status": "ok", "npv_cr": round(val, 2), "viable": val > 0, "assumptions_used": assump}


@register_model(
    "FM-017", "Internal Rate of Return (IRR)", CAT_B, "Intermediate",
    ["Financial Modelling and Planning", "Revenue Augmentation"], "Financial",
    ["cashflows_or_capex_and_annual_cf"],
    "IRR r* such that NPV(r*, cashflows) = 0",
    ["irr_pct"], ["project_life_years"],
)
def fm_017(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    built = _build_cashflows_from_inputs(inputs, defaults)
    if built is None:
        return missing_response("FM-017", ["cashflows (or capex_cr and annual_net_cf_cr)"])
    cfs, extra_a = built
    irr = irr_calc(cfs)
    return {
        "model_id": "FM-017", "status": "ok",
        "irr_pct": round(irr * 100.0, 2) if irr is not None else None,
        "note": "No sign change in cash flows; IRR undefined." if irr is None else "",
        "assumptions_used": extra_a,
    }


@register_model(
    "FM-018", "Modified IRR", CAT_B, "Advanced",
    ["Financial Modelling and Planning"], "Financial",
    ["cashflows_or_capex_and_annual_cf"],
    "MIRR = (FV(positive CFs at reinvest_rate) / PV(negative CFs at finance_rate))^(1/N) - 1",
    ["mirr_pct"], ["discount_rate", "loan_interest_rate"],
)
def fm_018(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    built = _build_cashflows_from_inputs(inputs, defaults)
    if built is None:
        return missing_response("FM-018", ["cashflows (or capex_cr and annual_net_cf_cr)"])
    cfs, extra_a = built
    n = len(cfs) - 1
    fin_r = float(inputs.get("finance_rate") if inputs.get("finance_rate") is not None else defaults["loan_interest_rate"])
    reinv_r = float(inputs.get("reinvest_rate") if inputs.get("reinvest_rate") is not None else defaults["discount_rate"])
    pv_neg = sum(-cf / ((1.0 + fin_r) ** t) for t, cf in enumerate(cfs) if cf < 0)
    fv_pos = sum(cf * ((1.0 + reinv_r) ** (n - t)) for t, cf in enumerate(cfs) if cf > 0)
    if pv_neg <= 0 or fv_pos <= 0 or n <= 0:
        return {"model_id": "FM-018", "status": "ok", "mirr_pct": None, "assumptions_used": extra_a}
    mirr = (fv_pos / pv_neg) ** (1.0 / n) - 1.0
    assump = {"finance_rate": f"{fin_r} (default — {status_tag})", "reinvest_rate": f"{reinv_r} (default — {status_tag})"}
    assump.update(extra_a)
    return {"model_id": "FM-018", "status": "ok", "mirr_pct": round(mirr * 100.0, 2), "assumptions_used": assump}


@register_model(
    "FM-019", "Discounted Payback Period", CAT_B, "Intermediate",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Financial",
    ["cashflows_or_capex_and_annual_cf"],
    "Earliest year T where cumulative discounted cash flow >= 0",
    ["discounted_payback_years", "recovers_within_life"], ["discount_rate", "project_life_years"],
)
def fm_019(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    built = _build_cashflows_from_inputs(inputs, defaults)
    if built is None:
        return missing_response("FM-019", ["cashflows (or capex_cr and annual_net_cf_cr)"])
    cfs, extra_a = built
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    cum = 0.0
    payback = None
    for t, cf in enumerate(cfs):
        pv = cf / ((1.0 + r) ** t)
        prev = cum
        cum += pv
        if t > 0 and prev < 0 <= cum:
            frac = -prev / pv if pv != 0 else 0.0
            payback = (t - 1) + frac
            break
    assump = assumptions_note(["discount_rate"], defaults, inputs, status_tag)
    assump.update(extra_a)
    return {
        "model_id": "FM-019", "status": "ok",
        "discounted_payback_years": round(payback, 2) if payback is not None else None,
        "recovers_within_life": payback is not None,
        "assumptions_used": assump,
    }


@register_model(
    "FM-020", "Benefit-Cost Ratio", CAT_B, "Intermediate",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["pv_benefits_cr", "pv_costs_cr"],
    "BCR = PV(Benefits) / PV(Costs)",
    ["bcr", "passes_bcr"], [],
)
def fm_020(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["pv_benefits_cr", "pv_costs_cr"])
    if miss:
        return missing_response("FM-020", miss)
    bcr = safe_div(float(inputs["pv_benefits_cr"]), float(inputs["pv_costs_cr"]))
    if bcr is None:
        return {"model_id": "FM-020", "status": "error", "message": "PV of costs must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-020", "status": "ok", "bcr": round(bcr, 3), "passes_bcr": bcr >= 1.0, "assumptions_used": {}}


@register_model(
    "FM-021", "Profitability Index", CAT_B, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    ["pv_future_cf_cr", "initial_capex_cr"],
    "PI = PV(Future Cash Flows) / Initial CAPEX",
    ["profitability_index"], [],
)
def fm_021(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["pv_future_cf_cr", "initial_capex_cr"])
    if miss:
        return missing_response("FM-021", miss)
    pi = safe_div(float(inputs["pv_future_cf_cr"]), float(inputs["initial_capex_cr"]))
    if pi is None:
        return {"model_id": "FM-021", "status": "error", "message": "Initial CAPEX must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-021", "status": "ok", "profitability_index": round(pi, 3), "assumptions_used": {}}


@register_model(
    "FM-022", "Equivalent Annual Cost", CAT_B, "Intermediate",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["npv_cost_cr"],
    "EAC = NPV(Costs) * CRF(r, N)",
    ["eac_cr_yr"], ["discount_rate", "project_life_years"],
)
def fm_022(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["npv_cost_cr"])
    if miss:
        return missing_response("FM-022", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    crf = (r * (1 + r) ** n) / (((1 + r) ** n) - 1) if r > 0 else 1.0 / n
    eac = float(inputs["npv_cost_cr"]) * crf
    return {
        "model_id": "FM-022", "status": "ok",
        "eac_cr_yr": round(eac, 2),
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-023", "Levelised Cost of Water", CAT_B, "Intermediate",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["capex_cr", "annual_opex_cr", "annual_volume_mld"],
    "LCOW (Rs/kL) = (CAPEX + sum(OPEX/(1+r)^t)) * 1e7 / sum(Volume_kL/(1+r)^t)",
    ["lcow_rs_per_kl"], ["discount_rate", "project_life_years"],
)
def fm_023(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_opex_cr", "annual_volume_mld"])
    if miss:
        return missing_response("FM-023", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    pv_factor = sum(1.0 / ((1.0 + r) ** t) for t in range(1, n + 1))
    pv_cost_rs = (float(inputs["capex_cr"]) + float(inputs["annual_opex_cr"]) * pv_factor) * 1e7
    pv_vol_kl = (float(inputs["annual_volume_mld"]) * 365000.0) * pv_factor
    lcow = safe_div(pv_cost_rs, pv_vol_kl)
    if lcow is None:
        return {"model_id": "FM-023", "status": "error", "message": "Volume must be positive.", "assumptions_used": {}}
    return {
        "model_id": "FM-023", "status": "ok",
        "lcow_rs_per_kl": round(lcow, 2),
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-024", "Loan EMI Calculator", CAT_B, "Basic",
    ["Financial Modelling and Planning"], "Financial",
    ["principal_cr"],
    "Annual Debt Service = P * r * (1+r)^N / ((1+r)^N - 1)",
    ["annual_emi_cr", "monthly_emi_cr", "total_interest_cr"], ["loan_interest_rate", "loan_tenure_years"],
)
def fm_024(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["principal_cr"])
    if miss:
        return missing_response("FM-024", miss)
    p = float(inputs["principal_cr"])
    r = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    n = int(inputs.get("loan_tenure_years") or defaults["loan_tenure_years"])
    ann_pmt = (p * r * ((1 + r) ** n)) / (((1 + r) ** n) - 1) if r > 0 else p / n
    rm = r / 12.0
    nm = n * 12
    mon_pmt = (p * rm * ((1 + rm) ** nm)) / (((1 + rm) ** nm) - 1) if rm > 0 else p / nm
    return {
        "model_id": "FM-024", "status": "ok",
        "annual_emi_cr": round(ann_pmt, 2),
        "monthly_emi_cr": round(mon_pmt, 3),
        "total_interest_cr": round(ann_pmt * n - p, 2),
        "assumptions_used": assumptions_note(["loan_interest_rate", "loan_tenure_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-025", "Present Value of Tariff Stream", CAT_B, "Intermediate",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Financial",
    ["annual_revenue_cr"],
    "PV = sum((Rev * (1 + esc)^(t-1)) / (1 + r)^t)",
    ["pv_tariff_stream_cr"], ["discount_rate", "tariff_escalation_rate", "project_life_years"],
)
def fm_025(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_revenue_cr"])
    if miss:
        return missing_response("FM-025", miss)
    rev0 = float(inputs["annual_revenue_cr"])
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    esc = float(inputs.get("tariff_escalation_rate") if inputs.get("tariff_escalation_rate") is not None else defaults["tariff_escalation_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    pv = sum((rev0 * ((1.0 + esc) ** (t - 1))) / ((1.0 + r) ** t) for t in range(1, n + 1))
    return {
        "model_id": "FM-025", "status": "ok",
        "pv_tariff_stream_cr": round(pv, 2),
        "assumptions_used": assumptions_note(["discount_rate", "tariff_escalation_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-026", "Future Value of Reserve Fund", CAT_B, "Basic",
    ["Financial Modelling and Planning"], "Financial",
    ["annual_contribution_cr", "years"],
    "FV = Annual Contribution * (((1 + r)^N - 1) / r)",
    ["future_value_cr"], ["discount_rate"],
)
def fm_026(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_contribution_cr", "years"])
    if miss:
        return missing_response("FM-026", miss)
    pmt = float(inputs["annual_contribution_cr"])
    n = int(inputs["years"])
    r = float(inputs.get("interest_rate") if inputs.get("interest_rate") is not None else defaults["discount_rate"])
    fv = pmt * ((((1.0 + r) ** n) - 1.0) / r) if r > 0 else pmt * n
    return {"model_id": "FM-026", "status": "ok", "future_value_cr": round(fv, 2), "assumptions_used": {"interest_rate": f"{r} (default — {status_tag})"}}


@register_model(
    "FM-027", "Real vs Nominal Rate Conversion", CAT_B, "Basic",
    ["Financial Modelling and Planning"], "Financial",
    ["nominal_rate"],
    "Fisher Equation: Real Rate = (1 + Nominal) / (1 + Inflation) - 1",
    ["real_rate_pct"], ["inflation_rate"],
)
def fm_027(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["nominal_rate"])
    if miss:
        return missing_response("FM-027", miss)
    nom = float(inputs["nominal_rate"])
    inf = float(inputs.get("inflation_rate") if inputs.get("inflation_rate") is not None else defaults["inflation_rate"])
    real_r = ((1.0 + nom) / (1.0 + inf)) - 1.0
    return {"model_id": "FM-027", "status": "ok", "real_rate_pct": round(real_r * 100.0, 2), "assumptions_used": assumptions_note(["inflation_rate"], defaults, inputs, status_tag)}


@register_model(
    "FM-028", "Escalation-adjusted Cash Flow", CAT_B, "Intermediate",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["base_revenue_cr", "base_opex_cr"],
    "CF_t = Rev_0*(1+rev_esc)^(t-1) - OPEX_0*(1+opex_esc)^(t-1)",
    ["escalated_cashflows_cr", "total_undiscounted_cr"], ["tariff_escalation_rate", "opex_escalation_rate", "project_life_years"],
)
def fm_028(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["base_revenue_cr", "base_opex_cr"])
    if miss:
        return missing_response("FM-028", miss)
    rev0, opex0 = float(inputs["base_revenue_cr"]), float(inputs["base_opex_cr"])
    re = float(inputs.get("tariff_escalation_rate") if inputs.get("tariff_escalation_rate") is not None else defaults["tariff_escalation_rate"])
    oe = float(inputs.get("opex_escalation_rate") if inputs.get("opex_escalation_rate") is not None else defaults["opex_escalation_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    cfs = [round(rev0 * ((1 + re) ** (t - 1)) - opex0 * ((1 + oe) ** (t - 1)), 2) for t in range(1, n + 1)]
    return {
        "model_id": "FM-028", "status": "ok",
        "escalated_cashflows_cr": cfs,
        "total_undiscounted_cr": round(sum(cfs), 2),
        "assumptions_used": assumptions_note(["tariff_escalation_rate", "opex_escalation_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-029", "Capital Recovery Factor", CAT_B, "Basic",
    ["Financial Modelling and Planning"], "Financial",
    [],
    "CRF = r(1+r)^N / ((1+r)^N - 1)",
    ["crf"], ["discount_rate", "project_life_years"],
)
def fm_029(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    crf = (r * ((1 + r) ** n)) / (((1 + r) ** n) - 1) if r > 0 else 1.0 / n
    return {
        "model_id": "FM-029", "status": "ok",
        "crf": round(crf, 5),
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-030", "Lifecycle Cost", CAT_B, "Intermediate",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["capex_cr", "annual_opex_cr"],
    "LCC = CAPEX + PV(OPEX) + PV(Replacement) - PV(Salvage)",
    ["lifecycle_cost_cr"], ["discount_rate", "opex_escalation_rate", "project_life_years"],
)
def fm_030(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-030", miss)
    capex = float(inputs["capex_cr"])
    opex0 = float(inputs["annual_opex_cr"])
    salvage = float(inputs.get("salvage_cr") or 0.0)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    oe = float(inputs.get("opex_escalation_rate") if inputs.get("opex_escalation_rate") is not None else defaults["opex_escalation_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    pv_opex = sum((opex0 * ((1 + oe) ** (t - 1))) / ((1 + r) ** t) for t in range(1, n + 1))
    pv_salvage = salvage / ((1 + r) ** n)
    lcc = capex + pv_opex - pv_salvage
    return {
        "model_id": "FM-030", "status": "ok",
        "lifecycle_cost_cr": round(lcc, 2),
        "pv_opex_cr": round(pv_opex, 2),
        "assumptions_used": assumptions_note(["discount_rate", "opex_escalation_rate", "project_life_years"], defaults, inputs, status_tag),
    }

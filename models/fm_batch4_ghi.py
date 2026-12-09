"""Batch 4: Category G (Comparison & Optimisation: FM-078 to FM-089), H (Economic & Social: FM-090 to FM-095), I (Advanced: FM-096 to FM-100)."""

from __future__ import annotations

import math
import random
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

CAT_G = "G. Comparison and Optimisation"
CAT_H = "H. Economic and Social Value"
CAT_I = "I. Advanced"


# === Category G: Comparison and Optimisation (FM-078 to FM-089) ===

@register_model(
    "FM-078", "Weighted Multi-criteria Scoring", CAT_G, "Intermediate",
    ["Operational Efficiency", "Performance Monitoring"], "Optimization",
    ["options", "weights"],
    "Score_i = sum(Weight_k * Score_ik); rank options descending",
    ["ranked_options", "top_option"], [],
)
def fm_078(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["options", "weights"])
    if miss:
        return missing_response("FM-078", miss)
    weights = inputs["weights"]  # dict {criterion: weight}
    scored = []
    for opt in inputs["options"]:
        s = sum(float(weights.get(k, 0.0)) * float(opt.get("scores", {}).get(k, 0.0)) for k in weights)
        scored.append({"name": opt.get("name", "Option"), "weighted_score": round(s, 2)})
    scored.sort(key=lambda x: x["weighted_score"], reverse=True)
    return {"model_id": "FM-078", "status": "ok", "ranked_options": scored, "top_option": scored[0]["name"] if scored else None, "assumptions_used": {}}


@register_model(
    "FM-079", "Least-cost Source Mix", CAT_G, "Advanced",
    ["Cost Optimization", "Operational Efficiency"], "Optimization",
    ["required_mld", "sources"],
    "Greedy merit-order allocation by lowest unit cost (Rs/kL) up to required MLD",
    ["selected_mix", "blended_cost_rs_per_kl", "unmet_mld"], [],
)
def fm_079(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["required_mld", "sources"])
    if miss:
        return missing_response("FM-079", miss)
    rem = float(inputs["required_mld"])
    srcs = sorted(inputs["sources"], key=lambda s: float(s["unit_cost_rs_per_kl"]))
    mix = []
    total_cost = 0.0
    allocated = 0.0
    for s in srcs:
        if rem <= 0:
            break
        take = min(rem, float(s["capacity_mld"]))
        if take > 0:
            mix.append({"name": s["name"], "allocated_mld": round(take, 2), "unit_cost_rs_per_kl": float(s["unit_cost_rs_per_kl"])})
            total_cost += take * float(s["unit_cost_rs_per_kl"])
            allocated += take
            rem -= take
    blended = safe_div(total_cost, allocated, 0.0)
    return {
        "model_id": "FM-079", "status": "ok",
        "selected_mix": mix,
        "blended_cost_rs_per_kl": round(blended or 0.0, 2),
        "unmet_mld": round(max(0.0, rem), 2),
        "assumptions_used": {},
    }


@register_model(
    "FM-080", "Make vs Buy", CAT_G, "Intermediate",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["make_capex_cr", "make_annual_opex_cr", "buy_annual_cost_cr"],
    "Compare PV(Make CAPEX + OPEX) vs PV(Buy Annual Cost)",
    ["pv_make_cr", "pv_buy_cr", "recommended_option", "net_savings_cr"], ["discount_rate", "project_life_years"],
)
def fm_080(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["make_capex_cr", "make_annual_opex_cr", "buy_annual_cost_cr"])
    if miss:
        return missing_response("FM-080", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    pv_f = sum(1.0 / ((1 + r) ** t) for t in range(1, n + 1))
    pv_make = float(inputs["make_capex_cr"]) + float(inputs["make_annual_opex_cr"]) * pv_f
    pv_buy = float(inputs["buy_annual_cost_cr"]) * pv_f
    rec = "Make (In-house Build)" if pv_make <= pv_buy else "Buy (External Offtake)"
    return {
        "model_id": "FM-080", "status": "ok",
        "pv_make_cr": round(pv_make, 2),
        "pv_buy_cr": round(pv_buy, 2),
        "recommended_option": rec,
        "net_savings_cr": round(abs(pv_buy - pv_make), 2),
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-081", "Own vs Lease", CAT_G, "Intermediate",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["purchase_capex_cr", "own_annual_om_cr", "annual_lease_cr"],
    "Compare PV(Own - Salvage) vs PV(Lease)",
    ["pv_own_cr", "pv_lease_cr", "recommended_option"], ["discount_rate", "project_life_years"],
)
def fm_081(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["purchase_capex_cr", "own_annual_om_cr", "annual_lease_cr"])
    if miss:
        return missing_response("FM-081", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    salv = float(inputs.get("salvage_cr") or 0.0)
    pv_f = sum(1.0 / ((1 + r) ** t) for t in range(1, n + 1))
    pv_own = float(inputs["purchase_capex_cr"]) + float(inputs["own_annual_om_cr"]) * pv_f - (salv / ((1 + r) ** n))
    pv_lease = float(inputs["annual_lease_cr"]) * pv_f
    return {
        "model_id": "FM-081", "status": "ok",
        "pv_own_cr": round(pv_own, 2),
        "pv_lease_cr": round(pv_lease, 2),
        "recommended_option": "Own" if pv_own <= pv_lease else "Lease",
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-082", "Phased vs Single-stage Investment", CAT_G, "Intermediate",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["single_stage_capex_cr", "phase1_capex_cr", "phase2_capex_cr", "phase2_year"],
    "Compare Single-stage CAPEX vs PV(Phase 1 + Phase 2 / (1+r)^T)",
    ["single_stage_pv_cr", "phased_pv_cr", "pv_capex_savings_cr", "prefer_phased"], ["discount_rate"],
)
def fm_082(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["single_stage_capex_cr", "phase1_capex_cr", "phase2_capex_cr", "phase2_year"])
    if miss:
        return missing_response("FM-082", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    s_c = float(inputs["single_stage_capex_cr"])
    ph_pv = float(inputs["phase1_capex_cr"]) + float(inputs["phase2_capex_cr"]) / ((1 + r) ** int(inputs["phase2_year"]))
    return {
        "model_id": "FM-082", "status": "ok",
        "single_stage_pv_cr": round(s_c, 2),
        "phased_pv_cr": round(ph_pv, 2),
        "pv_capex_savings_cr": round(s_c - ph_pv, 2),
        "prefer_phased": ph_pv < s_c,
        "assumptions_used": assumptions_note(["discount_rate"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-083", "Capacity Expansion Timing", CAT_G, "Intermediate",
    ["Operational Efficiency", "Financial Modelling and Planning"], "Forecasting",
    ["current_capacity_mld", "current_demand_mld", "annual_growth_rate"],
    "Year of breach t* = ln(Capacity / Demand) / ln(1 + g); Trigger Year = t* - Lead Time",
    ["years_until_full_utilisation", "recommended_start_in_years"], [],
)
def fm_083(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["current_capacity_mld", "current_demand_mld", "annual_growth_rate"])
    if miss:
        return missing_response("FM-083", miss)
    cap, dem, g = float(inputs["current_capacity_mld"]), float(inputs["current_demand_mld"]), float(inputs["annual_growth_rate"])
    lead = float(inputs.get("construction_years") or defaults["construction_years"])
    if dem <= 0 or cap <= 0 or g <= 0:
        return {"model_id": "FM-083", "status": "error", "message": "Capacity, demand, and growth rate must be positive.", "assumptions_used": {}}
    yrs = 0.0 if cap <= dem else math.log(cap / dem) / math.log(1.0 + g)
    return {
        "model_id": "FM-083", "status": "ok",
        "years_until_full_utilisation": round(yrs, 2),
        "recommended_start_in_years": round(max(0.0, yrs - lead), 2),
        "assumptions_used": {"construction_lead_years": f"{lead} (default — {status_tag})"},
    }


@register_model(
    "FM-084", "Project Ranking under Budget Limit", CAT_G, "Intermediate",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Optimization",
    ["budget_limit_cr", "projects"],
    "Rank projects by Profitability Index (NPV / CAPEX) and select within budget limit",
    ["selected_projects", "total_capex_used_cr", "total_npv_cr"], [],
)
def fm_084(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["budget_limit_cr", "projects"])
    if miss:
        return missing_response("FM-084", miss)
    rem = float(inputs["budget_limit_cr"])
    projs = sorted(
        [p for p in inputs["projects"] if float(p["npv_cr"]) > 0 and float(p["capex_cr"]) > 0],
        key=lambda p: float(p["npv_cr"]) / float(p["capex_cr"]),
        reverse=True,
    )
    sel, used_c, tot_npv = [], 0.0, 0.0
    for p in projs:
        c = float(p["capex_cr"])
        if c <= rem:
            sel.append(p["name"])
            rem -= c
            used_c += c
            tot_npv += float(p["npv_cr"])
    return {
        "model_id": "FM-084", "status": "ok",
        "selected_projects": sel,
        "total_capex_used_cr": round(used_c, 2),
        "total_npv_cr": round(tot_npv, 2),
        "assumptions_used": {},
    }


@register_model(
    "FM-085", "Economies of Scale Cost Curve", CAT_G, "Intermediate",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["ref_capex_cr", "ref_capacity_mld", "target_capacity_mld"],
    "Target CAPEX = Ref CAPEX * (Target Capacity / Ref Capacity)^0.65",
    ["estimated_capex_cr", "unit_capex_per_mld_cr"], [],
)
def fm_085(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["ref_capex_cr", "ref_capacity_mld", "target_capacity_mld"])
    if miss:
        return missing_response("FM-085", miss)
    rc, rcap, tcap = float(inputs["ref_capex_cr"]), float(inputs["ref_capacity_mld"]), float(inputs["target_capacity_mld"])
    exp = float(inputs.get("scale_exponent") or 0.65)
    if rcap <= 0 or tcap <= 0:
        return {"model_id": "FM-085", "status": "error", "message": "Capacities must be positive.", "assumptions_used": {}}
    est = rc * ((tcap / rcap) ** exp)
    return {
        "model_id": "FM-085", "status": "ok",
        "estimated_capex_cr": round(est, 2),
        "unit_capex_per_mld_cr": round(est / tcap, 2),
        "assumptions_used": {"scale_exponent": f"{exp} (standard 0.65 rule — {status_tag})"},
    }


@register_model(
    "FM-086", "Marginal Cost of Additional Capacity", CAT_G, "Basic",
    ["Cost Optimization", "Operational Efficiency"], "Financial",
    ["cost_before_cr", "cost_after_cr", "capacity_before_mld", "capacity_after_mld"],
    "Marginal Cost = (Cost After - Cost Before) / (Capacity After - Capacity Before)",
    ["marginal_cost_cr_per_mld"], [],
)
def fm_086(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["cost_before_cr", "cost_after_cr", "capacity_before_mld", "capacity_after_mld"])
    if miss:
        return missing_response("FM-086", miss)
    mc = safe_div(float(inputs["cost_after_cr"]) - float(inputs["cost_before_cr"]), float(inputs["capacity_after_mld"]) - float(inputs["capacity_before_mld"]))
    if mc is None:
        return {"model_id": "FM-086", "status": "error", "message": "Capacity change cannot be zero.", "assumptions_used": {}}
    return {"model_id": "FM-086", "status": "ok", "marginal_cost_cr_per_mld": round(mc, 2), "assumptions_used": {}}


@register_model(
    "FM-087", "Energy Efficiency Payback", CAT_G, "Basic",
    ["Cost Optimization", "Operational Efficiency"], "Financial",
    ["retrofit_capex_cr", "annual_energy_kwh_saved", "power_tariff_rs_per_kwh"],
    "Annual Savings = kWh Saved * Tariff / 1e7; Payback = CAPEX / Annual Savings",
    ["annual_savings_cr_yr", "simple_payback_years"], [],
)
def fm_087(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["retrofit_capex_cr", "annual_energy_kwh_saved", "power_tariff_rs_per_kwh"])
    if miss:
        return missing_response("FM-087", miss)
    sav = float(inputs["annual_energy_kwh_saved"]) * float(inputs["power_tariff_rs_per_kwh"]) / 1e7
    pb = safe_div(float(inputs["retrofit_capex_cr"]), sav)
    return {"model_id": "FM-087", "status": "ok", "annual_savings_cr_yr": round(sav, 2), "simple_payback_years": round(pb, 2) if pb is not None else None, "assumptions_used": {}}


@register_model(
    "FM-088", "Solar Captive Power Savings", CAT_G, "Intermediate",
    ["Cost Optimization", "Operational Efficiency"], "Financial",
    ["solar_mw", "grid_tariff_rs_per_kwh", "solar_lcoe_rs_per_kwh"],
    "Annual Savings = MW * 1500000 kWh/MW/yr * (Grid Tariff - Solar LCOE) / 1e7",
    ["annual_generation_mu", "annual_savings_cr_yr"], [],
)
def fm_088(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["solar_mw", "grid_tariff_rs_per_kwh", "solar_lcoe_rs_per_kwh"])
    if miss:
        return missing_response("FM-088", miss)
    cuf_kwh = float(inputs.get("kwh_per_mw_yr") or 1500000.0)
    gen_kwh = float(inputs["solar_mw"]) * cuf_kwh
    sav = gen_kwh * (float(inputs["grid_tariff_rs_per_kwh"]) - float(inputs["solar_lcoe_rs_per_kwh"])) / 1e7
    return {
        "model_id": "FM-088", "status": "ok",
        "annual_generation_mu": round(gen_kwh / 1e6, 2),
        "annual_savings_cr_yr": round(sav, 2),
        "assumptions_used": {"kwh_per_mw_yr": f"{cuf_kwh} (standard solar yield — {status_tag})"},
    }


@register_model(
    "FM-089", "Contract Bid Comparison (NPV of Bids)", CAT_G, "Intermediate",
    ["Cost Optimization", "Performance Monitoring"], "Financial",
    ["bids"],
    "Calculate NPV of lifecycle cost for each bid and rank lowest PV cost first",
    ["ranked_bids", "lowest_npv_bid"], ["discount_rate", "project_life_years"],
)
def fm_089(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["bids"])
    if miss:
        return missing_response("FM-089", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    pv_f = sum(1.0 / ((1 + r) ** t) for t in range(1, n + 1))
    ranked = []
    for b in inputs["bids"]:
        pv = float(b["capex_cr"]) + float(b["annual_om_cr"]) * pv_f
        ranked.append({"bidder": b["bidder"], "pv_cost_cr": round(pv, 2)})
    ranked.sort(key=lambda x: x["pv_cost_cr"])
    return {
        "model_id": "FM-089", "status": "ok",
        "ranked_bids": ranked,
        "lowest_npv_bid": ranked[0]["bidder"] if ranked else None,
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


# === Category H: Economic and Social Value (FM-090 to FM-095) ===

@register_model(
    "FM-090", "Economic IRR", CAT_H, "Advanced",
    ["Financial Modelling and Planning", "Business Development"], "Financial",
    ["capex_cr", "annual_economic_benefit_cr", "annual_opex_cr"],
    "EIRR using shadow-adjusted CAPEX/OPEX and full economic benefits",
    ["eirr_pct", "enpv_cr"], ["social_discount_rate", "shadow_wage_factor", "project_life_years"],
)
def fm_090(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_economic_benefit_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-090", miss)
    sr = float(inputs.get("social_discount_rate") if inputs.get("social_discount_rate") is not None else defaults["social_discount_rate"])
    swf = float(inputs.get("shadow_wage_factor") if inputs.get("shadow_wage_factor") is not None else defaults["shadow_wage_factor"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    econ_c = float(inputs["capex_cr"]) * swf
    econ_net = float(inputs["annual_economic_benefit_cr"]) - float(inputs["annual_opex_cr"]) * swf
    cfs = [-econ_c] + [econ_net] * n
    eirr = irr_calc(cfs)
    enpv = npv_calc(sr, cfs)
    return {
        "model_id": "FM-090", "status": "ok",
        "eirr_pct": round(eirr * 100.0, 2) if eirr is not None else None,
        "enpv_cr": round(enpv, 2),
        "assumptions_used": assumptions_note(["social_discount_rate", "shadow_wage_factor", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-091", "Social Cost-Benefit Analysis", CAT_H, "Intermediate",
    ["Business Development", "Performance Monitoring"], "Financial",
    ["pv_financial_benefits_cr", "pv_social_env_benefits_cr", "pv_total_costs_cr"],
    "Social BCR = (PV Financial + PV Social/Environmental Benefits) / PV Costs",
    ["social_bcr", "net_social_value_cr"], [],
)
def fm_091(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["pv_financial_benefits_cr", "pv_social_env_benefits_cr", "pv_total_costs_cr"])
    if miss:
        return missing_response("FM-091", miss)
    tot_b = float(inputs["pv_financial_benefits_cr"]) + float(inputs["pv_social_env_benefits_cr"])
    cost = float(inputs["pv_total_costs_cr"])
    sbcr = safe_div(tot_b, cost)
    return {"model_id": "FM-091", "status": "ok", "social_bcr": round(sbcr or 0.0, 2), "net_social_value_cr": round(tot_b - cost, 2), "assumptions_used": {}}


@register_model(
    "FM-092", "Investment Attracted per Rupee of Infrastructure", CAT_H, "Basic",
    ["Business Development", "Performance Monitoring"], "Financial",
    ["private_investment_cr", "public_infra_capex_cr"],
    "Leverage Ratio = Private Industrial Investment / Public Infrastructure CAPEX",
    ["investment_leverage_ratio"], [],
)
def fm_092(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["private_investment_cr", "public_infra_capex_cr"])
    if miss:
        return missing_response("FM-092", miss)
    rat = safe_div(float(inputs["private_investment_cr"]), float(inputs["public_infra_capex_cr"]))
    if rat is None:
        return {"model_id": "FM-092", "status": "error", "message": "Public CAPEX must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-092", "status": "ok", "investment_leverage_ratio": round(rat, 2), "assumptions_used": {}}


@register_model(
    "FM-093", "Jobs and Investment Multiplier", CAT_H, "Basic",
    ["Business Development"], "Forecasting",
    ["direct_jobs", "direct_investment_cr"],
    "Total Output = Direct Investment * Economic Multiplier; Total Jobs = Direct * Job Multiplier",
    ["total_economic_output_cr", "total_jobs_supported"], ["economic_multiplier"],
)
def fm_093(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["direct_jobs", "direct_investment_cr"])
    if miss:
        return missing_response("FM-093", miss)
    mult = float(inputs.get("economic_multiplier") if inputs.get("economic_multiplier") is not None else defaults["economic_multiplier"])
    j_mult = float(inputs.get("job_multiplier") or 1.8)
    return {
        "model_id": "FM-093", "status": "ok",
        "total_economic_output_cr": round(float(inputs["direct_investment_cr"]) * mult, 2),
        "total_jobs_supported": int(round(float(inputs["direct_jobs"]) * j_mult)),
        "assumptions_used": {**assumptions_note(["economic_multiplier"], defaults, inputs, status_tag), "job_multiplier": f"{j_mult} (default — {status_tag})"},
    }


@register_model(
    "FM-094", "Cost of Unserved Water", CAT_H, "Basic",
    ["Operational Efficiency", "Cost Optimization"], "Financial",
    ["unmet_demand_mld"],
    "Annual Disruption Cost = Unmet MLD * 365000 * Unserved Water Cost (Rs/kL) / 1e7",
    ["annual_unserved_cost_cr"], ["unserved_water_cost_rs_per_kl"],
)
def fm_094(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["unmet_demand_mld"])
    if miss:
        return missing_response("FM-094", miss)
    u_cost = float(inputs.get("unserved_water_cost_rs_per_kl") if inputs.get("unserved_water_cost_rs_per_kl") is not None else defaults["unserved_water_cost_rs_per_kl"])
    val = float(inputs["unmet_demand_mld"]) * 365000.0 * u_cost / 1e7
    return {"model_id": "FM-094", "status": "ok", "annual_unserved_cost_cr": round(val, 2), "assumptions_used": assumptions_note(["unserved_water_cost_rs_per_kl"], defaults, inputs, status_tag)}


@register_model(
    "FM-095", "Carbon Cost and Emissions Value", CAT_H, "Intermediate",
    ["Cost Optimization", "Performance Monitoring"], "Financial",
    ["annual_kwh_saved_or_used"],
    "Tonnes CO2e = kWh * Emission Factor / 1000; Value (Rs Cr) = Tonnes * Carbon Price / 1e7",
    ["annual_tonnes_co2e", "carbon_value_cr_yr"], ["co2_kg_per_kwh", "carbon_price_rs_per_tonne"],
)
def fm_095(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_kwh_saved_or_used"])
    if miss:
        return missing_response("FM-095", miss)
    ef = float(inputs.get("co2_kg_per_kwh") if inputs.get("co2_kg_per_kwh") is not None else defaults["co2_kg_per_kwh"])
    cp = float(inputs.get("carbon_price_rs_per_tonne") if inputs.get("carbon_price_rs_per_tonne") is not None else defaults["carbon_price_rs_per_tonne"])
    tonnes = float(inputs["annual_kwh_saved_or_used"]) * ef / 1000.0
    val_cr = tonnes * cp / 1e7
    return {
        "model_id": "FM-095", "status": "ok",
        "annual_tonnes_co2e": round(tonnes, 2),
        "carbon_value_cr_yr": round(val_cr, 3),
        "assumptions_used": assumptions_note(["co2_kg_per_kwh", "carbon_price_rs_per_tonne"], defaults, inputs, status_tag),
    }


# === Category I: Advanced (FM-096 to FM-100) ===

@register_model(
    "FM-096", "Real Options Valuation (Deferral)", CAT_I, "Advanced",
    ["Financial Modelling and Planning"], "Financial",
    ["build_now_npv_cr", "deferred_up_npv_cr", "deferred_down_npv_cr", "prob_up"],
    "Option Value = max(Build Now NPV, (p*max(0, Up) + (1-p)*max(0, Down)) / (1+r))",
    ["option_value_cr", "deferral_value_cr", "recommend_defer"], ["discount_rate"],
)
def fm_096(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["build_now_npv_cr", "deferred_up_npv_cr", "deferred_down_npv_cr", "prob_up"])
    if miss:
        return missing_response("FM-096", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    p = float(inputs["prob_up"])
    now = float(inputs["build_now_npv_cr"])
    defer_ev = (p * max(0.0, float(inputs["deferred_up_npv_cr"])) + (1.0 - p) * max(0.0, float(inputs["deferred_down_npv_cr"]))) / (1.0 + r)
    opt_val = max(now, defer_ev)
    return {
        "model_id": "FM-096", "status": "ok",
        "option_value_cr": round(opt_val, 2),
        "deferral_value_cr": round(max(0.0, defer_ev - now), 2),
        "recommend_defer": defer_ev > now,
        "assumptions_used": assumptions_note(["discount_rate"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-097", "Dynamic Tariff Optimisation", CAT_I, "Advanced",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Optimization",
    ["baseline_volume_mld", "base_tariff_rs_per_kl", "unit_opex_rs_per_kl", "min_dscr_target", "annual_debt_service_cr"],
    "Grid search optimal tariff meeting DSCR >= target while accounting for demand elasticity",
    ["optimal_tariff_rs_per_kl", "projected_volume_mld", "achieved_dscr"], ["price_elasticity_of_demand"],
)
def fm_097(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["baseline_volume_mld", "base_tariff_rs_per_kl", "unit_opex_rs_per_kl", "min_dscr_target", "annual_debt_service_cr"])
    if miss:
        return missing_response("FM-097", miss)
    v0 = float(inputs["baseline_volume_mld"])
    t0 = float(inputs["base_tariff_rs_per_kl"])
    u_opex = float(inputs["unit_opex_rs_per_kl"])
    target_dscr = float(inputs["min_dscr_target"])
    ads = float(inputs["annual_debt_service_cr"])
    elast = float(inputs.get("price_elasticity_of_demand") if inputs.get("price_elasticity_of_demand") is not None else defaults["price_elasticity_of_demand"])
    ce = float(inputs.get("collection_efficiency") or 0.80)
    best = None
    for step in range(-30, 101):
        t_try = max(10.0, t0 * (1.0 + step / 100.0))
        v_try = max(0.0, v0 * (1.0 + elast * ((t_try - t0) / t0)))
        rev = v_try * 365000.0 * t_try * ce / 1e7
        opex = v_try * 365000.0 * u_opex / 1e7
        dscr = safe_div(rev - opex, ads, 0.0) or 0.0
        if dscr >= target_dscr:
            best = {"optimal_tariff_rs_per_kl": round(t_try, 2), "projected_volume_mld": round(v_try, 2), "achieved_dscr": round(dscr, 2)}
            break
    if not best:
        return {"model_id": "FM-097", "status": "ok", "optimal_tariff_rs_per_kl": None, "note": "Target DSCR not achievable within +100% tariff range.", "assumptions_used": assumptions_note(["price_elasticity_of_demand"], defaults, inputs, status_tag)}
    return {"model_id": "FM-097", "status": "ok", **best, "assumptions_used": assumptions_note(["price_elasticity_of_demand"], defaults, inputs, status_tag)}


@register_model(
    "FM-098", "Stochastic Demand Cash Flow", CAT_I, "Advanced",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Predictive",
    ["base_demand_mld", "tariff_rs_per_kl", "unit_opex_rs_per_kl"],
    "Fixed-seed stochastic demand simulation over project life returning mean and P10 annual CF",
    ["mean_annual_cf_cr", "p10_annual_cf_cr", "seed_used"], ["monte_carlo_seed", "monte_carlo_trials"],
)
def fm_098(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["base_demand_mld", "tariff_rs_per_kl", "unit_opex_rs_per_kl"])
    if miss:
        return missing_response("FM-098", miss)
    d0 = float(inputs["base_demand_mld"])
    t_r = float(inputs["tariff_rs_per_kl"])
    u_opex = float(inputs["unit_opex_rs_per_kl"])
    ce = float(inputs.get("collection_efficiency") or 0.80)
    seed = int(inputs.get("monte_carlo_seed") if inputs.get("monte_carlo_seed") is not None else defaults["monte_carlo_seed"])
    trials = int(inputs.get("monte_carlo_trials") or defaults["monte_carlo_trials"])
    rng = random.Random(seed)
    cfs = []
    for _ in range(trials):
        d_sim = max(0.0, d0 * rng.gauss(1.0, 0.12))
        rev = d_sim * 365000.0 * t_r * ce / 1e7
        opex = d_sim * 365000.0 * u_opex / 1e7
        cfs.append(rev - opex)
    cfs.sort()
    return {
        "model_id": "FM-098", "status": "ok",
        "mean_annual_cf_cr": round(sum(cfs) / max(1, len(cfs)), 2),
        "p10_annual_cf_cr": round(cfs[int(0.10 * trials)], 2),
        "seed_used": seed,
        "assumptions_used": assumptions_note(["monte_carlo_seed", "monte_carlo_trials"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-099", "Integrated Projected Financial Statements", CAT_I, "Advanced",
    ["Financial Modelling and Planning"], "Financial",
    ["capex_cr", "annual_revenue_cr", "annual_opex_cr"],
    "3-statement linkage (P&L, Debt/Cash Flow, Asset Book Value) for Year 1-5",
    ["statements_5yr"], ["debt_share", "loan_interest_rate", "corporate_tax_rate", "depreciation_rate_slm"],
)
def fm_099(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_revenue_cr", "annual_opex_cr"])
    if miss:
        return missing_response("FM-099", miss)
    capex, rev0, opex0 = float(inputs["capex_cr"]), float(inputs["annual_revenue_cr"]), float(inputs["annual_opex_cr"])
    d_sh = float(inputs.get("debt_share") if inputs.get("debt_share") is not None else defaults["debt_share"])
    kd = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    tx = float(inputs.get("corporate_tax_rate") if inputs.get("corporate_tax_rate") is not None else defaults["corporate_tax_rate"])
    dep_r = float(inputs.get("depreciation_rate_slm") if inputs.get("depreciation_rate_slm") is not None else defaults["depreciation_rate_slm"])
    n_loan = int(inputs.get("loan_tenure_years") or defaults["loan_tenure_years"])
    debt = capex * d_sh
    ann_ds = (debt * kd * ((1 + kd) ** n_loan)) / (((1 + kd) ** n_loan) - 1) if kd > 0 else debt / n_loan
    dep = capex * dep_r
    net_block = capex
    cash = capex * (1 - d_sh) + debt - capex  # 0 at COD
    stmts = []
    for yr in range(1, 6):
        ebitda = rev0 - opex0
        interest = debt * kd
        princ = min(debt, max(0.0, ann_ds - interest))
        ebt = ebitda - dep - interest
        tax = max(0.0, ebt * tx)
        pat = ebt - tax
        net_block = max(0.0, net_block - dep)
        debt = max(0.0, debt - princ)
        cash += ebitda - tax - interest - princ
        stmts.append({
            "year": yr, "revenue_cr": round(rev0, 2), "ebitda_cr": round(ebitda, 2),
            "pat_cr": round(pat, 2), "closing_debt_cr": round(debt, 2),
            "closing_net_block_cr": round(net_block, 2), "closing_cash_cr": round(cash, 2),
        })
    return {
        "model_id": "FM-099", "status": "ok",
        "statements_5yr": stmts,
        "assumptions_used": assumptions_note(["debt_share", "loan_interest_rate", "corporate_tax_rate", "depreciation_rate_slm"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-100", "Multi-estate Consolidation and Capital Allocation", CAT_I, "Advanced",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Optimization",
    ["estates", "capital_budget_cr"],
    "Consolidate estate CAPEX, OPEX, Revenue, and allocate capital to highest NPV/CAPEX estates",
    ["consolidated_capex_cr", "consolidated_revenue_cr", "allocated_estates", "allocated_capex_cr"], [],
)
def fm_100(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["estates", "capital_budget_cr"])
    if miss:
        return missing_response("FM-100", miss)
    ests = inputs["estates"]
    tot_c = sum(float(e["capex_cr"]) for e in ests)
    tot_r = sum(float(e["annual_revenue_cr"]) for e in ests)
    rem = float(inputs["capital_budget_cr"])
    ranked = sorted(ests, key=lambda e: safe_div(float(e["npv_cr"]), float(e["capex_cr"]), 0.0) or 0.0, reverse=True)
    alloc, alloc_c = [], 0.0
    for e in ranked:
        c = float(e["capex_cr"])
        if c <= rem and float(e["npv_cr"]) > 0:
            alloc.append(e["name"])
            rem -= c
            alloc_c += c
    return {
        "model_id": "FM-100", "status": "ok",
        "consolidated_capex_cr": round(tot_c, 2),
        "consolidated_revenue_cr": round(tot_r, 2),
        "allocated_estates": alloc,
        "allocated_capex_cr": round(alloc_c, 2),
        "assumptions_used": {},
    }

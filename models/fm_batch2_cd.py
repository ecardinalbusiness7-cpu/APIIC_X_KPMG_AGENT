"""Batch 2: Category C (Tariff & Pricing: FM-031 to FM-042) and Category D (Funding & Financing: FM-043 to FM-055)."""

from __future__ import annotations

from typing import Any
from models.fm_core import (
    assumptions_note,
    check_required,
    missing_response,
    npv_calc,
    register_model,
    safe_div,
)

CAT_C = "C. Tariff and Pricing"
CAT_D = "D. Funding and Financing"


# === Category C: Tariff and Pricing (FM-031 to FM-042) ===

@register_model(
    "FM-031", "Cost-reflective Tariff", CAT_C, "Basic",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["annual_opex_cr", "annual_volume_mld"],
    "Cost-reflective Tariff (Rs/kL) = (OPEX * 1e7) / (Volume MLD * 365000 * Collection Efficiency)",
    ["cost_reflective_tariff_rs_per_kl"], ["collection_efficiency"],
)
def fm_031(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_opex_cr", "annual_volume_mld"])
    if miss:
        return missing_response("FM-031", miss)
    ce = float(inputs.get("collection_efficiency") if inputs.get("collection_efficiency") is not None else 0.80)
    t = safe_div(float(inputs["annual_opex_cr"]) * 1e7, float(inputs["annual_volume_mld"]) * 365000.0 * ce)
    if t is None:
        return {"model_id": "FM-031", "status": "error", "message": "Volume and collection efficiency must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-031", "status": "ok", "cost_reflective_tariff_rs_per_kl": round(t, 2), "assumptions_used": {"collection_efficiency": f"{ce} (default — {status_tag})"}}


@register_model(
    "FM-032", "Full Cost Recovery Tariff", CAT_C, "Intermediate",
    ["Financial Modelling and Planning", "Revenue Augmentation"], "Financial",
    ["capex_cr", "annual_opex_cr", "annual_volume_mld"],
    "FCR Tariff (Rs/kL) = ((OPEX + CAPEX * CRF) * 1e7) / (Volume MLD * 365000 * Collection Efficiency)",
    ["full_cost_recovery_tariff_rs_per_kl", "annualised_capex_cr"], ["discount_rate", "project_life_years"],
)
def fm_032(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_opex_cr", "annual_volume_mld"])
    if miss:
        return missing_response("FM-032", miss)
    r = float(inputs.get("discount_rate") if inputs.get("discount_rate") is not None else defaults["discount_rate"])
    n = int(inputs.get("project_life_years") or defaults["project_life_years"])
    ce = float(inputs.get("collection_efficiency") if inputs.get("collection_efficiency") is not None else 0.80)
    crf = (r * ((1 + r) ** n)) / (((1 + r) ** n) - 1) if r > 0 else 1.0 / n
    ann_capex = float(inputs["capex_cr"]) * crf
    t = safe_div((float(inputs["annual_opex_cr"]) + ann_capex) * 1e7, float(inputs["annual_volume_mld"]) * 365000.0 * ce)
    if t is None:
        return {"model_id": "FM-032", "status": "error", "message": "Volume must be positive.", "assumptions_used": {}}
    return {
        "model_id": "FM-032", "status": "ok",
        "full_cost_recovery_tariff_rs_per_kl": round(t, 2),
        "annualised_capex_cr": round(ann_capex, 2),
        "assumptions_used": assumptions_note(["discount_rate", "project_life_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-033", "Block (Tiered) Tariff", CAT_C, "Intermediate",
    ["Revenue Augmentation", "Cost Optimization"], "Rules-based",
    ["consumption_kl", "slabs"],
    "Sum consumption across progressive slab blocks * slab rate",
    ["total_bill_rs", "effective_tariff_rs_per_kl"], [],
)
def fm_033(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["consumption_kl", "slabs"])
    if miss:
        return missing_response("FM-033", miss)
    rem = float(inputs["consumption_kl"])
    slabs = inputs["slabs"]  # list of {"limit_kl": float|None, "rate_rs": float}
    bill = 0.0
    prev_limit = 0.0
    for s in slabs:
        if rem <= 0:
            break
        lim = s.get("limit_kl")
        rate = float(s["rate_rs"])
        band = rem if lim is None else min(rem, max(0.0, float(lim) - prev_limit))
        bill += band * rate
        rem -= band
        if lim is not None:
            prev_limit = float(lim)
    eff = safe_div(bill, float(inputs["consumption_kl"]), 0.0)
    return {"model_id": "FM-033", "status": "ok", "total_bill_rs": round(bill, 2), "effective_tariff_rs_per_kl": round(eff or 0.0, 2), "assumptions_used": {}}


@register_model(
    "FM-034", "Two-part Tariff (Fixed + Volumetric)", CAT_C, "Basic",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Financial",
    ["fixed_monthly_charge_rs", "consumption_kl_month", "volumetric_rate_rs_per_kl"],
    "Monthly Bill = Fixed Charge + (Consumption kL * Volumetric Rate)",
    ["monthly_bill_rs", "annual_bill_rs"], [],
)
def fm_034(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["fixed_monthly_charge_rs", "consumption_kl_month", "volumetric_rate_rs_per_kl"])
    if miss:
        return missing_response("FM-034", miss)
    m = float(inputs["fixed_monthly_charge_rs"]) + float(inputs["consumption_kl_month"]) * float(inputs["volumetric_rate_rs_per_kl"])
    return {"model_id": "FM-034", "status": "ok", "monthly_bill_rs": round(m, 2), "annual_bill_rs": round(m * 12.0, 2), "assumptions_used": {}}


@register_model(
    "FM-035", "Tariff by Industry Category", CAT_C, "Basic",
    ["Revenue Augmentation", "Business Development"], "Rules-based",
    ["base_tariff_rs_per_kl", "category_multiplier"],
    "Category Tariff = Base Tariff * Category Multiplier",
    ["category_tariff_rs_per_kl"], [],
)
def fm_035(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["base_tariff_rs_per_kl", "category_multiplier"])
    if miss:
        return missing_response("FM-035", miss)
    t = float(inputs["base_tariff_rs_per_kl"]) * float(inputs["category_multiplier"])
    return {"model_id": "FM-035", "status": "ok", "category_tariff_rs_per_kl": round(t, 2), "assumptions_used": {}}


@register_model(
    "FM-036", "Tariff Escalation Path", CAT_C, "Basic",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Forecasting",
    ["base_tariff_rs_per_kl", "years"],
    "Tariff_t = Tariff_0 * (1 + esc)^t",
    ["tariff_path_rs_per_kl", "final_year_tariff_rs_per_kl"], ["tariff_escalation_rate"],
)
def fm_036(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["base_tariff_rs_per_kl", "years"])
    if miss:
        return missing_response("FM-036", miss)
    t0 = float(inputs["base_tariff_rs_per_kl"])
    n = int(inputs["years"])
    esc = float(inputs.get("tariff_escalation_rate") if inputs.get("tariff_escalation_rate") is not None else defaults["tariff_escalation_rate"])
    path = [round(t0 * ((1.0 + esc) ** t), 2) for t in range(n + 1)]
    return {
        "model_id": "FM-036", "status": "ok",
        "tariff_path_rs_per_kl": path,
        "final_year_tariff_rs_per_kl": path[-1],
        "assumptions_used": assumptions_note(["tariff_escalation_rate"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-037", "Affordability Index", CAT_C, "Basic",
    ["Business Development", "Performance Monitoring"], "Financial",
    ["annual_utility_bill_cr", "unit_gva_or_turnover_cr"],
    "Affordability Burden (%) = (Annual Utility Bill / Industry Output or GVA) * 100",
    ["utility_share_of_output_pct", "affordable_under_3pct"], [],
)
def fm_037(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_utility_bill_cr", "unit_gva_or_turnover_cr"])
    if miss:
        return missing_response("FM-037", miss)
    share = safe_div(float(inputs["annual_utility_bill_cr"]) * 100.0, float(inputs["unit_gva_or_turnover_cr"]))
    if share is None:
        return {"model_id": "FM-037", "status": "error", "message": "Output/GVA must be positive.", "assumptions_used": {}}
    return {"model_id": "FM-037", "status": "ok", "utility_share_of_output_pct": round(share, 3), "affordable_under_3pct": share <= 3.0, "assumptions_used": {}}


@register_model(
    "FM-038", "Cross-subsidy Estimate", CAT_C, "Intermediate",
    ["Revenue Augmentation", "Cost Optimization"], "Financial",
    ["premium_volume_mld", "premium_tariff_rs", "subsidised_volume_mld", "subsidised_tariff_rs", "unit_cost_rs"],
    "Net Cross-subsidy (Rs Cr/yr) = (Premium Surplus - Subsidised Deficit)",
    ["net_cross_subsidy_cr_yr", "self_sustaining"], [],
)
def fm_038(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["premium_volume_mld", "premium_tariff_rs", "subsidised_volume_mld", "subsidised_tariff_rs", "unit_cost_rs"])
    if miss:
        return missing_response("FM-038", miss)
    uc = float(inputs["unit_cost_rs"])
    prem_surp = float(inputs["premium_volume_mld"]) * 365000.0 * (float(inputs["premium_tariff_rs"]) - uc) / 1e7
    sub_def = float(inputs["subsidised_volume_mld"]) * 365000.0 * (uc - float(inputs["subsidised_tariff_rs"])) / 1e7
    net = prem_surp - sub_def
    return {
        "model_id": "FM-038", "status": "ok",
        "premium_surplus_cr_yr": round(prem_surp, 2),
        "subsidy_requirement_cr_yr": round(sub_def, 2),
        "net_cross_subsidy_cr_yr": round(net, 2),
        "self_sustaining": net >= 0,
        "assumptions_used": {},
    }


@register_model(
    "FM-039", "Rental Rate for Built-up Space", CAT_C, "Basic",
    ["Revenue Augmentation", "Business Development"], "Financial",
    ["capex_per_sqft_rs", "target_yield_pct", "annual_om_per_sqft_rs"],
    "Monthly Rent (Rs/sqft) = ((CAPEX/sqft * Yield%) + Annual O&M/sqft) / (12 * Occupancy)",
    ["monthly_rent_rs_per_sqft"], [],
)
def fm_039(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_per_sqft_rs", "target_yield_pct", "annual_om_per_sqft_rs"])
    if miss:
        return missing_response("FM-039", miss)
    occ = float(inputs.get("occupancy_rate") or 0.85)
    ann_req = float(inputs["capex_per_sqft_rs"]) * (float(inputs["target_yield_pct"]) / 100.0) + float(inputs["annual_om_per_sqft_rs"])
    rent = safe_div(ann_req, 12.0 * occ)
    return {"model_id": "FM-039", "status": "ok", "monthly_rent_rs_per_sqft": round(rent or 0.0, 2), "assumptions_used": {"occupancy_rate": f"{occ} (default — {status_tag})"}}


@register_model(
    "FM-040", "Land Lease Premium and Allotment Price", CAT_C, "Basic",
    ["Business Development", "Revenue Augmentation"], "Financial",
    ["land_acquisition_cost_lakh_per_acre", "infra_dev_cost_lakh_per_acre", "saleable_ratio"],
    "Allotment Price (Rs Lakh/acre) = ((Land + Infra Cost) / Saleable Ratio) * (1 + Admin Margin)",
    ["allotment_price_lakh_per_acre"], [],
)
def fm_040(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["land_acquisition_cost_lakh_per_acre", "infra_dev_cost_lakh_per_acre", "saleable_ratio"])
    if miss:
        return missing_response("FM-040", miss)
    margin = float(inputs.get("admin_margin_pct") or 0.10)
    base = safe_div(float(inputs["land_acquisition_cost_lakh_per_acre"]) + float(inputs["infra_dev_cost_lakh_per_acre"]), float(inputs["saleable_ratio"]))
    if base is None:
        return {"model_id": "FM-040", "status": "error", "message": "Saleable ratio must be positive.", "assumptions_used": {}}
    price = base * (1.0 + margin)
    return {"model_id": "FM-040", "status": "ok", "allotment_price_lakh_per_acre": round(price, 2), "assumptions_used": {"admin_margin_pct": f"{margin} (default — {status_tag})"}}


@register_model(
    "FM-041", "Late Payment Interest and Penalty", CAT_C, "Basic",
    ["Revenue Augmentation", "Performance Monitoring"], "Rules-based",
    ["overdue_amount_cr", "days_overdue"],
    "Penalty = Overdue * Annual Penalty Rate * (Days Overdue / 365)",
    ["interest_penalty_cr", "total_due_cr"], ["late_payment_penalty_annual"],
)
def fm_041(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["overdue_amount_cr", "days_overdue"])
    if miss:
        return missing_response("FM-041", miss)
    rate = float(inputs.get("late_payment_penalty_annual") if inputs.get("late_payment_penalty_annual") is not None else defaults["late_payment_penalty_annual"])
    amt = float(inputs["overdue_amount_cr"])
    pen = amt * rate * (float(inputs["days_overdue"]) / 365.0)
    return {
        "model_id": "FM-041", "status": "ok",
        "interest_penalty_cr": round(pen, 4),
        "total_due_cr": round(amt + pen, 4),
        "assumptions_used": assumptions_note(["late_payment_penalty_annual"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-042", "Demand Response to Tariff Change", CAT_C, "Intermediate",
    ["Revenue Augmentation", "Financial Modelling and Planning"], "Forecasting",
    ["baseline_volume_mld", "old_tariff_rs_per_kl", "new_tariff_rs_per_kl"],
    "New Volume = Base Volume * (1 + Elasticity * ((New Tariff - Old Tariff) / Old Tariff))",
    ["projected_volume_mld", "volume_change_pct"], ["price_elasticity_of_demand"],
)
def fm_042(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["baseline_volume_mld", "old_tariff_rs_per_kl", "new_tariff_rs_per_kl"])
    if miss:
        return missing_response("FM-042", miss)
    old_t = float(inputs["old_tariff_rs_per_kl"])
    if old_t <= 0:
        return {"model_id": "FM-042", "status": "error", "message": "Old tariff must be positive.", "assumptions_used": {}}
    elast = float(inputs.get("price_elasticity_of_demand") if inputs.get("price_elasticity_of_demand") is not None else defaults["price_elasticity_of_demand"])
    pct_t = (float(inputs["new_tariff_rs_per_kl"]) - old_t) / old_t
    pct_q = elast * pct_t
    new_v = max(0.0, float(inputs["baseline_volume_mld"]) * (1.0 + pct_q))
    return {
        "model_id": "FM-042", "status": "ok",
        "projected_volume_mld": round(new_v, 2),
        "volume_change_pct": round(pct_q * 100.0, 2),
        "assumptions_used": assumptions_note(["price_elasticity_of_demand"], defaults, inputs, status_tag),
    }


# === Category D: Funding and Financing (FM-043 to FM-055) ===

@register_model(
    "FM-043", "Debt Service Coverage Ratio", CAT_D, "Intermediate",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Financial",
    ["ebitda_cr_yr", "annual_debt_service_cr"],
    "DSCR = Cash Flow Available for Debt Service (EBITDA - Tax) / Annual Debt Service",
    ["dscr", "bankable_over_1_25x"], ["corporate_tax_rate"],
)
def fm_043(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["ebitda_cr_yr", "annual_debt_service_cr"])
    if miss:
        return missing_response("FM-043", miss)
    tax_r = float(inputs.get("corporate_tax_rate") if inputs.get("corporate_tax_rate") is not None else 0.0)
    cfads = float(inputs["ebitda_cr_yr"]) * (1.0 - tax_r)
    dscr = safe_div(cfads, float(inputs["annual_debt_service_cr"]))
    if dscr is None:
        return {"model_id": "FM-043", "status": "error", "message": "Debt service must be positive.", "assumptions_used": {}}
    return {
        "model_id": "FM-043", "status": "ok",
        "dscr": round(dscr, 2),
        "bankable_over_1_25x": dscr >= 1.25,
        "assumptions_used": {"corporate_tax_rate": f"{tax_r} ({'user input' if inputs.get('corporate_tax_rate') is not None else '0 pre-tax / default'})"},
    }


@register_model(
    "FM-044", "Loan Amortisation Schedule", CAT_D, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    ["principal_cr"],
    "Year-by-year opening balance, interest, principal repayment, and closing balance",
    ["annual_debt_service_cr", "schedule"], ["loan_interest_rate", "loan_tenure_years"],
)
def fm_044(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["principal_cr"])
    if miss:
        return missing_response("FM-044", miss)
    p = float(inputs["principal_cr"])
    r = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    n = int(inputs.get("loan_tenure_years") or defaults["loan_tenure_years"])
    pmt = (p * r * ((1 + r) ** n)) / (((1 + r) ** n) - 1) if r > 0 else p / n
    bal = p
    sched = []
    for yr in range(1, n + 1):
        interest = bal * r
        princ = min(bal, pmt - interest)
        end_bal = max(0.0, bal - princ)
        sched.append({"year": yr, "opening_cr": round(bal, 2), "interest_cr": round(interest, 2), "principal_cr": round(princ, 2), "closing_cr": round(end_bal, 2)})
        bal = end_bal
    return {
        "model_id": "FM-044", "status": "ok",
        "annual_debt_service_cr": round(pmt, 2),
        "schedule": sched,
        "assumptions_used": assumptions_note(["loan_interest_rate", "loan_tenure_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-045", "Weighted Average Cost of Capital", CAT_D, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    [],
    "WACC = (E/(D+E))*Ke + (D/(D+E))*Kd*(1 - Tax)",
    ["wacc_pct"], ["debt_share", "equity_share", "cost_of_equity", "loan_interest_rate", "corporate_tax_rate"],
)
def fm_045(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    wd = float(inputs.get("debt_share") if inputs.get("debt_share") is not None else defaults["debt_share"])
    we = float(inputs.get("equity_share") if inputs.get("equity_share") is not None else defaults["equity_share"])
    ke = float(inputs.get("cost_of_equity") if inputs.get("cost_of_equity") is not None else defaults["cost_of_equity"])
    kd = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    tx = float(inputs.get("corporate_tax_rate") if inputs.get("corporate_tax_rate") is not None else defaults["corporate_tax_rate"])
    tot = wd + we
    if tot <= 0:
        return {"model_id": "FM-045", "status": "error", "message": "Debt + Equity share must be positive.", "assumptions_used": {}}
    wacc = (we / tot) * ke + (wd / tot) * kd * (1.0 - tx)
    return {
        "model_id": "FM-045", "status": "ok",
        "wacc_pct": round(wacc * 100.0, 2),
        "assumptions_used": assumptions_note(["debt_share", "equity_share", "cost_of_equity", "loan_interest_rate", "corporate_tax_rate"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-046", "Funding Gap", CAT_D, "Basic",
    ["Financial Modelling and Planning", "Performance Monitoring"], "Financial",
    ["total_capex_cr", "committed_funding_cr"],
    "Funding Gap = Total CAPEX - Committed Budget/Grants/Debt",
    ["funding_gap_cr", "funded_pct"], [],
)
def fm_046(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["total_capex_cr", "committed_funding_cr"])
    if miss:
        return missing_response("FM-046", miss)
    capex = float(inputs["total_capex_cr"])
    comm = float(inputs["committed_funding_cr"])
    gap = max(0.0, capex - comm)
    pct = safe_div(comm * 100.0, capex, 0.0)
    return {"model_id": "FM-046", "status": "ok", "funding_gap_cr": round(gap, 2), "funded_pct": round(pct or 0.0, 2), "assumptions_used": {}}


@register_model(
    "FM-047", "Viability Gap Funding Sizing", CAT_D, "Intermediate",
    ["Financial Modelling and Planning", "Business Development"], "Financial",
    ["capex_cr", "pv_future_cf_cr"],
    "Required VGF (Rs Cr) = max(0, CAPEX - PV(Future Cash Flows))",
    ["vgf_required_cr", "vgf_pct_of_capex"], [],
)
def fm_047(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "pv_future_cf_cr"])
    if miss:
        return missing_response("FM-047", miss)
    capex = float(inputs["capex_cr"])
    vgf = max(0.0, capex - float(inputs["pv_future_cf_cr"]))
    pct = safe_div(vgf * 100.0, capex, 0.0)
    return {"model_id": "FM-047", "status": "ok", "vgf_required_cr": round(vgf, 2), "vgf_pct_of_capex": round(pct or 0.0, 2), "assumptions_used": {}}


@register_model(
    "FM-048", "Debt-Equity Mix Comparison", CAT_D, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    ["capex_cr", "ebitda_cr_yr"],
    "Compare WACC and DSCR across 60:40, 70:30, and 80:20 debt-equity mixes",
    ["mix_comparison", "recommended_mix"], ["loan_interest_rate", "loan_tenure_years", "cost_of_equity"],
)
def fm_048(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "ebitda_cr_yr"])
    if miss:
        return missing_response("FM-048", miss)
    capex, ebitda = float(inputs["capex_cr"]), float(inputs["ebitda_cr_yr"])
    kd = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    ke = float(inputs.get("cost_of_equity") if inputs.get("cost_of_equity") is not None else defaults["cost_of_equity"])
    n = int(inputs.get("loan_tenure_years") or defaults["loan_tenure_years"])
    tx = float(inputs.get("corporate_tax_rate") if inputs.get("corporate_tax_rate") is not None else defaults["corporate_tax_rate"])
    rows = []
    for d_pct in (0.60, 0.70, 0.80):
        e_pct = 1.0 - d_pct
        debt = capex * d_pct
        ann_ds = (debt * kd * ((1 + kd) ** n)) / (((1 + kd) ** n) - 1) if kd > 0 else debt / n
        dscr = safe_div(ebitda, ann_ds, 0.0)
        wacc = e_pct * ke + d_pct * kd * (1 - tx)
        rows.append({"debt_pct": int(d_pct * 100), "equity_pct": int(e_pct * 100), "debt_cr": round(debt, 2), "annual_ds_cr": round(ann_ds, 2), "dscr": round(dscr or 0.0, 2), "wacc_pct": round(wacc * 100, 2)})
    bankable = [r for r in rows if r["dscr"] >= 1.25]
    best = min(bankable, key=lambda x: x["wacc_pct"]) if bankable else rows[0]
    return {
        "model_id": "FM-048", "status": "ok",
        "mix_comparison": rows,
        "recommended_mix": f"{best['debt_pct']}:{best['equity_pct']}",
        "assumptions_used": assumptions_note(["loan_interest_rate", "loan_tenure_years", "cost_of_equity"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-049", "Interest During Construction", CAT_D, "Intermediate",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["debt_amount_cr"],
    "IDC = sum(Drawdown_t * Interest Rate * (Construction Years - t + 0.5))",
    ["idc_cr", "total_capitalised_debt_cr"], ["loan_interest_rate", "construction_years"],
)
def fm_049(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["debt_amount_cr"])
    if miss:
        return missing_response("FM-049", miss)
    debt = float(inputs["debt_amount_cr"])
    r = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    cy = int(inputs.get("construction_years") or defaults["construction_years"])
    # Equal annual drawdowns mid-year convention
    draw = debt / max(1, cy)
    idc = sum(draw * r * (cy - t + 0.5) for t in range(1, cy + 1))
    return {
        "model_id": "FM-049", "status": "ok",
        "idc_cr": round(idc, 2),
        "total_capitalised_debt_cr": round(debt + idc, 2),
        "assumptions_used": assumptions_note(["loan_interest_rate", "construction_years"], defaults, inputs, status_tag),
    }


@register_model(
    "FM-050", "Sinking Fund", CAT_D, "Basic",
    ["Financial Modelling and Planning"], "Financial",
    ["target_corpus_cr", "years"],
    "Annual Deposit = Target * r / ((1 + r)^N - 1)",
    ["annual_deposit_cr"], ["discount_rate"],
)
def fm_050(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["target_corpus_cr", "years"])
    if miss:
        return missing_response("FM-050", miss)
    tgt, n = float(inputs["target_corpus_cr"]), int(inputs["years"])
    r = float(inputs.get("interest_rate") if inputs.get("interest_rate") is not None else defaults["discount_rate"])
    dep = (tgt * r) / (((1 + r) ** n) - 1) if r > 0 else tgt / n
    return {"model_id": "FM-050", "status": "ok", "annual_deposit_cr": round(dep, 2), "assumptions_used": {"interest_rate": f"{r} (default — {status_tag})"}}


@register_model(
    "FM-051", "Bond Coupon and Borrowing Cost", CAT_D, "Intermediate",
    ["Financial Modelling and Planning"], "Financial",
    ["bond_issue_cr", "coupon_rate", "tenure_years"],
    "Effective Cost = (Annual Coupon + Amortised Issuance Cost) / Net Proceeds",
    ["annual_coupon_cr", "effective_borrowing_cost_pct"], [],
)
def fm_051(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["bond_issue_cr", "coupon_rate", "tenure_years"])
    if miss:
        return missing_response("FM-051", miss)
    issue = float(inputs["bond_issue_cr"])
    c = float(inputs["coupon_rate"])
    n = int(inputs["tenure_years"])
    issuance_pct = float(inputs.get("issuance_cost_pct") or 0.015)
    issuance_cr = issue * issuance_pct
    ann_coupon = issue * c
    eff = safe_div(ann_coupon + (issuance_cr / max(1, n)), issue - issuance_cr, c)
    return {
        "model_id": "FM-051", "status": "ok",
        "annual_coupon_cr": round(ann_coupon, 2),
        "effective_borrowing_cost_pct": round((eff or c) * 100.0, 2),
        "assumptions_used": {"issuance_cost_pct": f"{issuance_pct} (default — {status_tag})"},
    }


@register_model(
    "FM-052", "Hybrid Annuity Model Payments", CAT_D, "Advanced",
    ["Financial Modelling and Planning", "Cost Optimization"], "Financial",
    ["capex_cr", "annual_om_cr"],
    "HAM 40% Govt Grant during construction + 60% semi-annual annuity + O&M",
    ["govt_construction_grant_cr", "developer_annuity_principal_cr", "annual_annuity_cr", "total_annual_govt_outgo_cr"], ["loan_interest_rate", "loan_tenure_years"],
)
def fm_052(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_om_cr"])
    if miss:
        return missing_response("FM-052", miss)
    capex = float(inputs["capex_cr"])
    om = float(inputs["annual_om_cr"])
    grant_pct = float(inputs.get("ham_grant_pct") or 0.40)
    r = float(inputs.get("loan_interest_rate") if inputs.get("loan_interest_rate") is not None else defaults["loan_interest_rate"])
    n = int(inputs.get("annuity_years") or defaults["loan_tenure_years"])
    grant = capex * grant_pct
    ann_princ = capex - grant
    ann_pmt = (ann_princ * r * ((1 + r) ** n)) / (((1 + r) ** n) - 1) if r > 0 else ann_princ / n
    return {
        "model_id": "FM-052", "status": "ok",
        "govt_construction_grant_cr": round(grant, 2),
        "developer_annuity_principal_cr": round(ann_princ, 2),
        "annual_annuity_cr": round(ann_pmt, 2),
        "total_annual_govt_outgo_cr": round(ann_pmt + om, 2),
        "assumptions_used": {"ham_grant_pct": f"{grant_pct} (APIIC HAM norm)", **assumptions_note(["loan_interest_rate"], defaults, inputs, status_tag)},
    }


@register_model(
    "FM-053", "PPP Revenue Sharing", CAT_D, "Intermediate",
    ["Revenue Augmentation", "Business Development"], "Financial",
    ["annual_gross_revenue_cr", "authority_share_pct"],
    "Authority Share = Gross Revenue * Share%; Developer Share = Gross Revenue - Authority Share",
    ["authority_revenue_cr", "developer_revenue_cr"], [],
)
def fm_053(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["annual_gross_revenue_cr", "authority_share_pct"])
    if miss:
        return missing_response("FM-053", miss)
    rev = float(inputs["annual_gross_revenue_cr"])
    auth = rev * (float(inputs["authority_share_pct"]) / 100.0)
    return {"model_id": "FM-053", "status": "ok", "authority_revenue_cr": round(auth, 2), "developer_revenue_cr": round(rev - auth, 2), "assumptions_used": {}}


@register_model(
    "FM-054", "BOT vs DBFOT Comparison", CAT_D, "Intermediate",
    ["Financial Modelling and Planning", "Business Development"], "Financial",
    ["capex_cr", "annual_om_cr", "annual_revenue_cr"],
    "Compares public upfront funding (BOT) vs private financing & life-cycle transfer (DBFOT)",
    ["bot_public_capex_cr", "dbfot_public_capex_cr", "dbfot_equity_irr_proxy_pct"], ["discount_rate", "project_life_years"],
)
def fm_054(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["capex_cr", "annual_om_cr", "annual_revenue_cr"])
    if miss:
        return missing_response("FM-054", miss)
    capex, om, rev = float(inputs["capex_cr"]), float(inputs["annual_om_cr"]), float(inputs["annual_revenue_cr"])
    vgf_cap = float(inputs.get("vgf_share") or 0.40)
    net_cf = rev - om
    roce = safe_div(net_cf * 100.0, capex, 0.0)
    return {
        "model_id": "FM-054", "status": "ok",
        "bot_public_capex_cr": round(capex * vgf_cap, 2),
        "dbfot_public_capex_cr": 0.0,
        "dbfot_equity_irr_proxy_pct": round(roce or 0.0, 2),
        "assumptions_used": {"vgf_share": f"{vgf_cap} (default — {status_tag})"},
    }


@register_model(
    "FM-055", "Public Sector Comparator vs PPP (Value for Money)", CAT_D, "Advanced",
    ["Cost Optimization", "Financial Modelling and Planning"], "Financial",
    ["psc_pv_cost_cr", "ppp_pv_cost_cr"],
    "VfM (Rs Cr) = PSC Risk-Adjusted PV Cost - PPP PV Cost",
    ["vfm_savings_cr", "vfm_pct", "prefer_ppp"], [],
)
def fm_055(inputs: dict[str, Any], defaults: dict[str, Any], status_tag: str) -> dict[str, Any]:
    miss = check_required(inputs, ["psc_pv_cost_cr", "ppp_pv_cost_cr"])
    if miss:
        return missing_response("FM-055", miss)
    psc, ppp = float(inputs["psc_pv_cost_cr"]), float(inputs["ppp_pv_cost_cr"])
    vfm = psc - ppp
    pct = safe_div(vfm * 100.0, psc, 0.0)
    return {
        "model_id": "FM-055", "status": "ok",
        "vfm_savings_cr": round(vfm, 2),
        "vfm_pct": round(pct or 0.0, 2),
        "prefer_ppp": vfm > 0,
        "assumptions_used": {},
    }

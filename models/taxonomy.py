"""Single authoritative taxonomy and dynamic 6-step derivation builder for APIIC AquaPlan.

Defines the fixed 6 Business Pillars, 7 Model Types, all named Models, and all 33 Tools
in one place, and builds the 6-step workflow and Basis of Selection from actual run data.
"""

from __future__ import annotations

import re
from typing import Any

BUSINESS_PILLARS: tuple[str, ...] = (
    "Business Development",
    "Revenue Augmentation",
    "Cost Optimization",
    "Financial Modelling and Planning",
    "Operational Efficiency",
    "Performance Monitoring",
)

MODEL_TYPES: tuple[str, ...] = (
    "Rules-based",
    "Forecasting",
    "Optimization",
    "GIS-based",
    "Financial",
    "Predictive",
    "AI and Language",
)


def cap_words(text: str, max_words: int = 20) -> str:
    """Ensure formal, single-line text within max_words."""
    cleaned = " ".join(str(text or "").split()).strip()
    if not cleaned:
        return "Not available"
    words = cleaned.split(" ")
    if len(words) <= max_words:
        return cleaned
    trimmed = " ".join(words[:max_words]).rstrip(",;:")
    if not trimmed.endswith((".", "!", "?")):
        trimmed += "."
    return trimmed


MODELS_REGISTRY: dict[str, dict[str, Any]] = {
    "M1_DEMAND_FORECAST": {
        "name": "Demand Forecasting Model",
        "short_name": "Demand Forecasting",
        "type": "Forecasting",
        "pillars": ["Business Development", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M2_SOURCE_AVAILABILITY", "M5_INFRA_CAPEX", "M6_OPERATING_COST"],
        "receives_from": [],
        "why_chosen": "needed to establish baseline water demand",
        "what_it_did": "projected industrial park demand in million litres daily",
    },
    "M2_SOURCE_AVAILABILITY": {
        "name": "Source Availability Model",
        "short_name": "Source Availability",
        "type": "Optimization",
        "pillars": ["Operational Efficiency", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M3_GIS_DISTANCE", "M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M1_DEMAND_FORECAST"],
        "why_chosen": "needed to match demand against usable supplies",
        "what_it_did": "checked spare reservoir, canal, and treatment plant yields",
    },
    "M3_GIS_DISTANCE": {
        "name": "GIS & Distance Model",
        "short_name": "GIS & Distance",
        "type": "GIS-based",
        "pillars": ["Cost Optimization", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": ["M4_ELEVATION_ENERGY", "M5_INFRA_CAPEX"],
        "receives_from": ["M2_SOURCE_AVAILABILITY"],
        "why_chosen": "needed to measure pipeline conveyance lengths",
        "what_it_did": "computed source-to-park distances across supply corridors",
    },
    "M4_ELEVATION_ENERGY": {
        "name": "Elevation & Energy Model",
        "short_name": "Elevation & Energy",
        "type": "Optimization",
        "pillars": ["Cost Optimization", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": ["M6_OPERATING_COST"],
        "receives_from": ["M3_GIS_DISTANCE"],
        "why_chosen": "needed to account for pumping lift requirements",
        "what_it_did": "applied terrain elevation factors to energy estimates",
    },
    "M5_INFRA_CAPEX": {
        "name": "Infrastructure Investment Model",
        "short_name": "Infrastructure Investment",
        "type": "Financial",
        "pillars": ["Financial Modelling and Planning", "Cost Optimization"],
        "execution_mode": "computed",
        "feeds": ["M7_REVENUE_RECOVERY", "M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M1_DEMAND_FORECAST", "M3_GIS_DISTANCE"],
        "why_chosen": "needed to size upfront capital expenditure",
        "what_it_did": "estimated pipeline and treatment plant build costs",
    },
    "M6_OPERATING_COST": {
        "name": "Operating Cost Model",
        "short_name": "Operating Cost",
        "type": "Financial",
        "pillars": ["Cost Optimization", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M7_REVENUE_RECOVERY", "M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M1_DEMAND_FORECAST", "M4_ELEVATION_ENERGY"],
        "why_chosen": "needed to quantify recurring annual running costs",
        "what_it_did": "calculated yearly pumping and treatment expenses",
    },
    "M7_REVENUE_RECOVERY": {
        "name": "Revenue & Cost Recovery Model",
        "short_name": "Revenue & Cost Recovery",
        "type": "Financial",
        "pillars": ["Revenue Augmentation", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M5_INFRA_CAPEX", "M6_OPERATING_COST"],
        "why_chosen": "needed to test tariff income against costs",
        "what_it_did": "computed annual revenue, cost recovery, and payback",
    },
    "M8_SOURCE_PRIORITIZATION": {
        "name": "Source Prioritisation & Scenario Model",
        "short_name": "Source Prioritisation",
        "type": "Optimization",
        "pillars": ["Financial Modelling and Planning", "Cost Optimization", "Revenue Augmentation"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": ["M2_SOURCE_AVAILABILITY", "M5_INFRA_CAPEX", "M6_OPERATING_COST", "M7_REVENUE_RECOVERY"],
        "why_chosen": "needed to rank competing supply strategies",
        "what_it_did": "ordered scenarios by net revenue and viability",
    },
    "M_WHATIF_OVERRIDE": {
        "name": "Scenario Sensitivity & What-If Model",
        "short_name": "Scenario Sensitivity",
        "type": "Financial",
        "pillars": ["Financial Modelling and Planning", "Revenue Augmentation"],
        "execution_mode": "computed",
        "feeds": ["M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M7_REVENUE_RECOVERY"],
        "why_chosen": "needed to test tariff or demand adjustments",
        "what_it_did": "recalculated financial impact under updated assumptions",
    },
    "M_DATA_VALIDATION": {
        "name": "Data Completeness & Range Rules",
        "short_name": "Data Validation",
        "type": "Rules-based",
        "pillars": ["Operational Efficiency", "Performance Monitoring"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to verify input integrity before planning",
        "what_it_did": "checked coordinates, capacities, and tariff bounds",
    },
    "M_INVESTOR_SUITABILITY": {
        "name": "Land & Water Suitability Rules",
        "short_name": "Site Suitability",
        "type": "Rules-based",
        "pillars": ["Business Development", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": ["M_INCREMENTAL_CAPEX"],
        "receives_from": [],
        "why_chosen": "needed to screen districts for investor requirements",
        "what_it_did": "filtered sites meeting land and water thresholds",
    },
    "M_INCREMENTAL_CAPEX": {
        "name": "Incremental Investor CAPEX Model",
        "short_name": "Incremental CAPEX",
        "type": "Financial",
        "pillars": ["Business Development", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": ["M_INVESTOR_SUITABILITY"],
        "why_chosen": "needed to price extra supply for new investors",
        "what_it_did": "estimated added infrastructure investment per matched site",
    },
    "M_REVENUE_ARREARS": {
        "name": "Billing Recovery & Asset Utilisation Model",
        "short_name": "Billing Recovery",
        "type": "Predictive",
        "pillars": ["Revenue Augmentation", "Performance Monitoring"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to locate uncollected dues and idle capacity",
        "what_it_did": "quantified arrears and recoverable asset revenue",
    },
    "M_PROJECT_MONITORING": {
        "name": "Schedule & CAPEX Overrun Risk Model",
        "short_name": "Project Monitoring",
        "type": "Predictive",
        "pillars": ["Performance Monitoring", "Cost Optimization"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to spot works behind schedule or budget",
        "what_it_did": "flagged delayed projects and capital cost overruns",
    },
    "M_DATASET_AGGREGATION": {
        "name": "Dynamic Dataset Aggregation & Ranking",
        "short_name": "Metric Aggregation",
        "type": "Optimization",
        "pillars": ["Performance Monitoring", "Financial Modelling and Planning", "Cost Optimization"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to summarise records by district or category",
        "what_it_did": "grouped and ranked operational metrics across entries",
    },
    "M_ESTATE_360_JOIN": {
        "name": "Cross-Dataset District Profile Model",
        "short_name": "District Profile",
        "type": "GIS-based",
        "pillars": ["Business Development", "Operational Efficiency", "Revenue Augmentation", "Performance Monitoring"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to unify all records for one district",
        "what_it_did": "combined demand, route, land, and billing profiles",
    },
    "M_RECONCILIATION": {
        "name": "Cross-Source Reconciliation Rules",
        "short_name": "Source Reconciliation",
        "type": "Rules-based",
        "pillars": ["Performance Monitoring", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to align strategy figures with operational records",
        "what_it_did": "compared reported totals against baseline tables",
    },
    "M_PRECOMPUTED_RETRIEVAL": {
        "name": "Stored Benchmark & Policy Lookup",
        "short_name": "Benchmark Lookup",
        "type": "Rules-based",
        "pillars": ["Financial Modelling and Planning", "Operational Efficiency"],
        "execution_mode": "precomputed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to fetch verified policy and cost benchmarks",
        "what_it_did": "retrieved stored results without running new projections",
    },
    "M_LANGUAGE_SEARCH": {
        "name": "Knowledge & Document Search Model",
        "short_name": "Knowledge Search",
        "type": "AI and Language",
        "pillars": ["Business Development", "Operational Efficiency", "Financial Modelling and Planning"],
        "execution_mode": "precomputed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": "needed to locate relevant verified policy answers",
        "what_it_did": "retrieved stored results from curated reference briefs",
    },
}

from models.financial_suite import FINANCIAL_MODELS_REGISTRY as _FM_REG
for _fid, _fmeta in _FM_REG.items():
    MODELS_REGISTRY[_fid] = {
        "name": f"{_fid} {_fmeta['name']}",
        "short_name": _fid,
        "type": _fmeta["model_type"],
        "pillars": [p for p in _fmeta["pillars"] if p in BUSINESS_PILLARS],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "why_chosen": f"needed for {_fmeta['category'].lower()} evaluation",
        "what_it_did": _fmeta["method"].lower(),
    }


TOOL_REGISTRY: dict[str, dict[str, Any]] = {
    "get_district_water_summary": {
        "pillars": ["Financial Modelling and Planning", "Cost Optimization", "Operational Efficiency"],
        "models": ["M1_DEMAND_FORECAST", "M2_SOURCE_AVAILABILITY", "M8_SOURCE_PRIORITIZATION"],
        "datasets": ["estates.csv", "demand.csv", "sources.csv", "routes.csv"],
        "execution_mode": "computed",
    },
    "list_water_sources": {
        "pillars": ["Operational Efficiency", "Financial Modelling and Planning"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["sources.csv"],
        "execution_mode": "precomputed",
    },
    "list_estates": {
        "pillars": ["Business Development", "Operational Efficiency"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["estates.csv"],
        "execution_mode": "precomputed",
    },
    "get_demand_summary": {
        "pillars": ["Business Development", "Financial Modelling and Planning"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["demand.csv", "estates.csv"],
        "execution_mode": "precomputed",
    },
    "get_route_details": {
        "pillars": ["Cost Optimization", "Operational Efficiency"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["routes.csv", "sources.csv", "estates.csv"],
        "execution_mode": "precomputed",
    },
    "get_policy_tariffs_and_benchmarks": {
        "pillars": ["Financial Modelling and Planning", "Revenue Augmentation", "Cost Optimization"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["tariffs.csv", "cost_benchmarks.csv", "priority_rules.csv", "groundwater_quality.csv"],
        "execution_mode": "precomputed",
    },
    "list_alternative_scenarios": {
        "pillars": ["Financial Modelling and Planning", "Performance Monitoring"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["alternative_scenarios.csv"],
        "execution_mode": "precomputed",
    },
    "list_land_bank_and_investors": {
        "pillars": ["Business Development", "Operational Efficiency"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["land_bank.csv", "investor_requests.csv", "estates.csv"],
        "execution_mode": "precomputed",
    },
    "get_framework_registry": {
        "pillars": ["Performance Monitoring", "Operational Efficiency"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["agents_registry.yaml", "parameters.yaml"],
        "execution_mode": "precomputed",
    },
    "run_data_validation": {
        "pillars": ["Operational Efficiency", "Performance Monitoring"],
        "models": ["M_DATA_VALIDATION"],
        "datasets": ["estates.csv", "demand.csv", "sources.csv", "routes.csv", "tariffs.csv"],
        "execution_mode": "computed",
    },
    "run_water_source_pipeline": {
        "pillars": ["Financial Modelling and Planning", "Cost Optimization", "Revenue Augmentation", "Operational Efficiency"],
        "models": [
            "M1_DEMAND_FORECAST",
            "M2_SOURCE_AVAILABILITY",
            "M3_GIS_DISTANCE",
            "M4_ELEVATION_ENERGY",
            "M5_INFRA_CAPEX",
            "M6_OPERATING_COST",
            "M7_REVENUE_RECOVERY",
            "M8_SOURCE_PRIORITIZATION",
        ],
        "datasets": ["estates.csv", "demand.csv", "sources.csv", "routes.csv", "tariffs.csv", "alternative_scenarios.csv"],
        "execution_mode": "computed",
    },
    "run_whatif_analysis": {
        "pillars": ["Financial Modelling and Planning", "Revenue Augmentation"],
        "models": ["M_WHATIF_OVERRIDE", "M7_REVENUE_RECOVERY", "M8_SOURCE_PRIORITIZATION"],
        "datasets": ["tariffs.csv", "demand.csv", "alternative_scenarios.csv"],
        "execution_mode": "computed",
    },
    "run_investor_facilitation": {
        "pillars": ["Business Development", "Operational Efficiency", "Financial Modelling and Planning"],
        "models": ["M_INVESTOR_SUITABILITY", "M_INCREMENTAL_CAPEX"],
        "datasets": ["land_bank.csv", "estates.csv", "demand.csv", "sources.csv"],
        "execution_mode": "computed",
    },
    "run_revenue_agent": {
        "pillars": ["Revenue Augmentation", "Performance Monitoring"],
        "models": ["M_REVENUE_ARREARS"],
        "datasets": ["billing_collections.csv", "estates.csv"],
        "execution_mode": "computed",
    },
    "run_project_monitoring_agent": {
        "pillars": ["Performance Monitoring", "Cost Optimization"],
        "models": ["M_PROJECT_MONITORING"],
        "datasets": ["project_progress.csv", "estates.csv"],
        "execution_mode": "computed",
    },
    "get_deck_knowledge": {
        "pillars": ["Financial Modelling and Planning", "Operational Efficiency"],
        "models": ["M_LANGUAGE_SEARCH"],
        "datasets": ["deck_narrative.json"],
        "execution_mode": "precomputed",
    },
    "get_reuse_model_comparison": {
        "pillars": ["Financial Modelling and Planning", "Cost Optimization"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_reuse_types.csv", "deck_type4_blend.csv"],
        "execution_mode": "precomputed",
    },
    "get_desalination_scenarios": {
        "pillars": ["Financial Modelling and Planning", "Business Development"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_desal_scenarios.csv", "deck_desal_assumptions.csv"],
        "execution_mode": "precomputed",
    },
    "get_stp_conveyance_plan": {
        "pillars": ["Cost Optimization", "Financial Modelling and Planning"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_stp_conveyance.csv", "deck_stp_revenue.csv"],
        "execution_mode": "precomputed",
    },
    "get_cetp_economics": {
        "pillars": ["Financial Modelling and Planning", "Revenue Augmentation"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_cetp_assumptions.csv", "deck_cetp_economics.csv", "deck_cetp_finance_impact.csv"],
        "execution_mode": "precomputed",
    },
    "get_business_models": {
        "pillars": ["Financial Modelling and Planning", "Business Development"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_business_models.csv", "deck_ham_structure.csv"],
        "execution_mode": "precomputed",
    },
    "get_case_studies": {
        "pillars": ["Business Development", "Operational Efficiency"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_case_studies.csv"],
        "execution_mode": "precomputed",
    },
    "get_surface_water_constraints": {
        "pillars": ["Operational Efficiency", "Cost Optimization"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_surface_sources.csv", "deck_surface_constraints.csv"],
        "execution_mode": "precomputed",
    },
    "get_deck_demand_projection": {
        "pillars": ["Business Development", "Financial Modelling and Planning"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["deck_demand.csv", "deck_growth_outlook.csv"],
        "execution_mode": "precomputed",
    },
    "calculate_opex_with_adjustments": {
        "pillars": ["Cost Optimization", "Financial Modelling and Planning"],
        "models": ["M3_GIS_DISTANCE", "M4_ELEVATION_ENERGY", "M6_OPERATING_COST"],
        "datasets": ["deck_opex_adjustment_rules.csv", "parameters.yaml"],
        "execution_mode": "computed",
    },
    "calculate_breakeven": {
        "pillars": ["Financial Modelling and Planning", "Revenue Augmentation"],
        "models": ["M7_REVENUE_RECOVERY"],
        "datasets": ["tariffs.csv", "parameters.yaml"],
        "execution_mode": "computed",
    },
    "reconcile_deck_vs_csv": {
        "pillars": ["Performance Monitoring", "Operational Efficiency"],
        "models": ["M_RECONCILIATION"],
        "datasets": ["deck_demand.csv", "demand.csv", "deck_surface_sources.csv", "sources.csv"],
        "execution_mode": "computed",
    },
    "get_source_ref": {
        "pillars": ["Performance Monitoring"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["data/*.csv", "data/deck/*.csv"],
        "execution_mode": "precomputed",
    },
    "search_faq_bank": {
        "pillars": ["Business Development", "Operational Efficiency", "Financial Modelling and Planning"],
        "models": ["M_LANGUAGE_SEARCH"],
        "datasets": ["FAQ_BANK.csv", "deck_narrative.json"],
        "execution_mode": "precomputed",
    },
    "search_all_data_sources": {
        "pillars": ["Operational Efficiency", "Performance Monitoring", "Financial Modelling and Planning"],
        "models": ["M_LANGUAGE_SEARCH"],
        "datasets": ["data/*.csv", "data/deck/*.csv", "deck_narrative.json"],
        "execution_mode": "precomputed",
    },
    "query_ap_water_scenario": {
        "pillars": ["Operational Efficiency", "Financial Modelling and Planning"],
        "models": ["M_PRECOMPUTED_RETRIEVAL"],
        "datasets": ["ap_water_scenario.csv", "ap_water_faqs.csv"],
        "execution_mode": "precomputed",
    },
    "analyze_dataset_metrics": {
        "pillars": ["Performance Monitoring", "Financial Modelling and Planning", "Cost Optimization"],
        "models": ["M_DATASET_AGGREGATION"],
        "datasets": ["data/*.csv", "data/deck/*.csv"],
        "execution_mode": "computed",
    },
    "cross_dataset_estate_profile": {
        "pillars": ["Business Development", "Operational Efficiency", "Revenue Augmentation", "Performance Monitoring"],
        "models": ["M_ESTATE_360_JOIN"],
        "datasets": ["estates.csv", "demand.csv", "routes.csv", "groundwater_quality.csv", "land_bank.csv", "billing_collections.csv", "project_progress.csv"],
        "execution_mode": "computed",
    },
    "run_financial_model": {
        "pillars": [],
        "models": [],
        "datasets": ["config/financial_defaults.yaml", "estates.csv", "demand.csv", "tariffs.csv", "deck_stp_conveyance.csv"],
        "execution_mode": "computed",
    },
    "run_financial_chain": {
        "pillars": [],
        "models": [],
        "datasets": ["config/financial_defaults.yaml", "estates.csv", "demand.csv", "tariffs.csv", "deck_stp_conveyance.csv"],
        "execution_mode": "computed",
    },
}


STEP6_FIXED_TEXT = "Results and assumptions are for review by authorised APIIC officials. Final decisions rest with them."


def _is_tool_failed(tc: dict[str, Any], raw_out: Any) -> tuple[bool, str]:
    if isinstance(raw_out, dict) and raw_out.get("error"):
        return True, str(raw_out["error"])
    summary = tc.get("output_summary")
    if isinstance(summary, dict) and summary.get("error"):
        return True, str(summary["error"])
    if isinstance(summary, str) and summary.lower().startswith("error"):
        return True, summary
    return False, ""


def _format_parameters(tool_calls: list[dict[str, Any]]) -> str:
    params: list[str] = []
    for tc in tool_calls:
        args = tc.get("args") or {}
        for k, v in args.items():
            if v in (None, "", [], {}):
                continue
            label = k.replace("_", " ")
            if isinstance(v, list):
                params.append(f"{label}: {len(v)} selected")
            else:
                params.append(f"{label}: {v}")
    return ", ".join(params[:6]) if params else "Not available"


def _extract_datasets_for_tool(tool_name: str, args: dict[str, Any], raw_out: Any) -> list[str]:
    base = list(TOOL_REGISTRY.get(tool_name, {}).get("datasets", []))
    concrete = []
    if isinstance(args, dict) and args.get("dataset"):
        concrete.append(str(args["dataset"]))
    if isinstance(raw_out, dict) and isinstance(raw_out.get("source_refs"), list):
        for r in raw_out["source_refs"]:
            ds = r.get("dataset")
            if ds and ds not in concrete:
                concrete.append(ds)
    return (concrete or base)[:6]


def _extract_assumptions_list(raw_outputs: list[Any], calculations: list[dict[str, Any]]) -> list[str]:
    items: list[str] = []
    for raw_out in raw_outputs:
        if isinstance(raw_out, dict):
            a = raw_out.get("assumptions")
            if isinstance(a, dict):
                for k, v in list(a.items())[:4]:
                    items.append(f"{k.replace('_', ' ').title()}: {v}")
            elif isinstance(a, list):
                for x in a[:4]:
                    items.append(str(x))
            au = raw_out.get("assumptions_used")
            if isinstance(au, dict):
                for k, v in list(au.items())[:8]:
                    items.append(f"{k}: {v}")
    if not items and calculations:
        for c in calculations:
            for inp in c.get("inputs", []):
                if str(inp.get("type", "")).lower() == "assumption":
                    items.append(f"{inp.get('name')}: {inp.get('value')}")
            if items:
                break
    # Deduplicate while preserving order
    seen: set[str] = set()
    unique: list[str] = []
    for it in items:
        if it not in seen:
            seen.add(it)
            unique.append(cap_words(it, 20))
    return unique[:4] if unique else ["Not available"]


def _extract_step2_check(raw_outputs: list[Any], failed_tools: list[str], tool_calls: list[dict[str, Any]]) -> dict[str, str]:
    if not tool_calls:
        return {"availability": "Not available", "flagged": "No data check recorded"}
    if failed_tools and len(failed_tools) == len(tool_calls):
        return {"availability": "Required data unavailable due to tool failure.", "flagged": "Execution error flagged."}
    for raw_out in raw_outputs:
        if isinstance(raw_out, dict) and isinstance(raw_out.get("data_quality_report"), dict):
            dq = raw_out["data_quality_report"]
            total = dq.get("total_issues", 0)
            if total == 0:
                return {
                    "availability": "Required estate, demand, source, route, and tariff data available.",
                    "flagged": "No missing or inconsistent values flagged.",
                }
            return {
                "availability": "Required planning datasets loaded with validation checks.",
                "flagged": f"Flagged {total} data issue(s) for review.",
            }
        if isinstance(raw_out, dict) and "total_issues" in raw_out:
            total = raw_out.get("total_issues", 0)
            return {
                "availability": "Required validation datasets available.",
                "flagged": f"Flagged {total} missing or inconsistent value(s).",
            }
    return {
        "availability": "Required records available for this request.",
        "flagged": "No data check recorded",
    }


def _extract_scenarios(raw_outputs: list[Any]) -> list[str]:
    scenarios: list[str] = []
    for raw_out in raw_outputs:
        if not isinstance(raw_out, dict):
            continue
        sr = raw_out.get("scenario_ranking")
        if isinstance(sr, dict) and isinstance(sr.get("ranked_scenarios"), list):
            for s in sr["ranked_scenarios"][:3]:
                name = s.get("scenario") or s.get("name")
                if name and name not in scenarios:
                    scenarios.append(str(name))
        if isinstance(raw_out.get("scenarios"), list):
            for s in raw_out["scenarios"][:3]:
                name = s.get("scenario") or s.get("name") or s.get("scenario_name")
                if name and name not in scenarios:
                    scenarios.append(str(name))
    return scenarios


def _clean_plain_line(text: str) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", str(text or ""))
    s = s.replace("**", "").replace("*", "").replace("`", "")
    s = re.sub(r"\s+", " ", s).strip()
    return s


def _extract_step5_recommendations(
    raw_outputs: list[Any],
    answer: str,
    failed_tools: list[str],
    succeeded_tools: list[str],
) -> list[str]:
    if failed_tools and not succeeded_tools:
        return ["Execution failed; no recommendation could be generated."]

    recs: list[str] = []
    for raw_out in raw_outputs:
        if not isinstance(raw_out, dict):
            continue
        # Pipeline / What-if
        sr = raw_out.get("scenario_ranking")
        if isinstance(sr, dict) and isinstance(sr.get("ranked_scenarios"), list) and sr["ranked_scenarios"]:
            ranked = sr["ranked_scenarios"]
            top = ranked[0]
            t = raw_out.get("totals") or raw_out.get("after_totals") or {}
            recs.append(cap_words(
                f"Prioritise {top.get('scenario', 'top scenario')} based on ₹{t.get('total_capex_Cr', 'Not available')} Cr capital and {t.get('overall_cost_recovery_ratio', 'Not available')}x recovery.",
                20,
            ))
            if len(ranked) > 1:
                alt = ranked[1]
                recs.append(cap_words(
                    f"Alternative {alt.get('scenario', 'option')} compared with ₹{alt.get('net_revenue_Cr_yr', 'Not available')} Cr/yr net revenue.",
                    20,
                ))
            return recs
        if "after_totals" in raw_out and isinstance(raw_out["after_totals"], dict):
            at = raw_out["after_totals"]
            recs.append(cap_words(
                f"Adjusted tariff yields {at.get('overall_cost_recovery_ratio', 'Not available')}x cost recovery and ₹{at.get('net_revenue_Cr_yr', 'Not available')} Cr/yr net revenue.",
                20,
            ))
            bt = raw_out.get("before_totals") or {}
            if bt:
                recs.append(cap_words(
                    f"Baseline comparison showed {bt.get('overall_cost_recovery_ratio', 'Not available')}x recovery before tariff adjustment.",
                    20,
                ))
            return recs
        if "payback_years" in raw_out:
            recs.append(cap_words(
                f"Project achieves {raw_out.get('payback_years')} year payback with ₹{raw_out.get('annual_net_Cr_yr')} Cr/yr net cashflow.",
                20,
            ))
            return recs
        if "recommended_estates" in raw_out:
            ests = raw_out.get("recommended_estates") or []
            recs.append(cap_words(
                f"Shortlist {', '.join(str(e) for e in ests[:3]) or 'matching districts'} meeting land and live water criteria.",
                20,
            ))
            return recs
        if "final_outputs" in raw_out and isinstance(raw_out["final_outputs"], dict):
            fo = raw_out["final_outputs"]
            npv = fo.get("npv_cr")
            irr = fo.get("irr_pct")
            pb = fo.get("discounted_payback_years") or fo.get("payback_years")
            if npv is not None:
                recs.append(cap_words(
                    f"Financial evaluation shows NPV ₹{npv} Cr, IRR {irr}%, and payback {pb} years.",
                    20,
                ))
                return recs
        if "districts_with_deficit_count" in raw_out:
            recs.append(cap_words(
                f"Address water deficits across {raw_out['districts_with_deficit_count']} priority districts with targeted supply additions.",
                20,
            ))
            return recs

    # Fallback: extract first substantive line from Situation or Recommendations in answer
    if answer:
        for section_hdr in ("## Recommendations", "## Situation"):
            if section_hdr in answer:
                part = answer.split(section_hdr, 1)[1].split("## ", 1)[0]
                for ln in part.splitlines():
                    cleaned = _clean_plain_line(ln.lstrip("-•*0123456789. "))
                    if len(cleaned) > 15 and not cleaned.lower().startswith(("action |", "---", "|")):
                        recs.append(cap_words(cleaned, 20))
                        break
            if recs:
                break

    if not recs:
        recs.append("Recommendation derived from verified records for this request.")
    return recs


def _pillar_specific_reason(pillar: str, params_str: str, step5_recs: list[str]) -> str:
    has_tariff = "tariff" in params_str.lower()
    reasons = {
        "Business Development": "assesses industrial land capacity and investor readiness across districts.",
        "Revenue Augmentation": (
            "evaluates tariff changes, collection efficiency, and cost recovery."
            if has_tariff
            else "measures water revenue potential and recoverable billing arrears."
        ),
        "Cost Optimization": "compares capital and operating costs across supply and routing options.",
        "Financial Modelling and Planning": "projects capital investment, recurring expenses, and funding viability.",
        "Operational Efficiency": "verifies live water availability, route feasibility, and delivery reliability.",
        "Performance Monitoring": "tracks project schedules, data completeness, and operational variances.",
    }
    return cap_words(reasons.get(pillar, "supports evaluation of this planning request."), 20)


def _build_model_sequence(model_execs: dict[str, dict[str, Any]]) -> str:
    if len(model_execs) < 2:
        return ""
    ordered: list[str] = []
    for mid, me in model_execs.items():
        if any(f in model_execs for f in me["feeds"]) or any(u in model_execs for u in me["receives_from"]):
            sname = MODELS_REGISTRY[mid]["short_name"]
            if sname not in ordered:
                ordered.append(sname)
    if len(ordered) < 2:
        return ""
    if len(ordered) == 2:
        return cap_words(f"{ordered[0]} feeds {ordered[1]}.", 20)
    return cap_words(f"{ordered[0]} feeds {ordered[1]} through {ordered[-1]}.", 20)


def build_decision_flow(
    question: str,
    tool_calls: list[dict[str, Any]] | None = None,
    raw_outputs: list[Any] | None = None,
    calculations: list[dict[str, Any]] | None = None,
    source_refs: list[dict[str, Any]] | None = None,
    mode: str = "",
    answer: str = "",
) -> dict[str, Any]:
    """Build the 6-step workflow and Basis of Selection from actual run data."""
    tool_calls = tool_calls or []
    raw_outputs = raw_outputs or []
    calculations = calculations or []
    full_question = " ".join(str(question or "").split()).strip() or "Not available"

    if mode == "scope_guard":
        return {
            "all_pillars": list(BUSINESS_PILLARS),
            "pillars": [],
            "models": [],
            "datasets": [],
            "tools": [],
            "status": "scope_guard",
            "steps": {
                "step1_receive": {"request": full_question, "parameters": "Not available", "datasets": []},
                "step2_check": {"availability": "Not available", "flagged": "No data check recorded"},
                "step3_identify": {"pillars": [], "models": []},
                "step4_analyse": {"models": [], "sequence": "", "scenarios": []},
                "step5_recommend": ["Request is outside APIIC water and infrastructure scope."],
                "step6_review": {"fixed_note": STEP6_FIXED_TEXT, "assumptions": ["Not available"]},
            },
            "basis_of_selection": {
                "pillars": ["No business pillar applies to this out-of-scope request."],
                "models": ["No analytical model ran for this request."],
            },
        }

    if not tool_calls:
        return {
            "all_pillars": list(BUSINESS_PILLARS),
            "pillars": [],
            "models": [],
            "datasets": [],
            "tools": [],
            "status": "no_tools",
            "steps": {
                "step1_receive": {"request": full_question, "parameters": "Not available", "datasets": []},
                "step2_check": {"availability": "Not available", "flagged": "No data check recorded"},
                "step3_identify": {"pillars": [], "models": []},
                "step4_analyse": {"models": [], "sequence": "", "scenarios": []},
                "step5_recommend": _extract_step5_recommendations(raw_outputs, answer, [], []),
                "step6_review": {"fixed_note": STEP6_FIXED_TEXT, "assumptions": ["Not available"]},
            },
            "basis_of_selection": {
                "pillars": ["No business pillar applies because no tools ran."],
                "models": ["No analytical model ran for this response."],
            },
        }

    used_tools: list[str] = []
    used_datasets: list[str] = []
    model_execs: dict[str, dict[str, Any]] = {}
    failed_tools: list[str] = []
    succeeded_tools: list[str] = []
    assumptions_list = _extract_assumptions_list(raw_outputs, calculations)
    assump_summary = "; ".join(assumptions_list[:2]) if assumptions_list != ["Not available"] else "Not available"

    for idx, tc in enumerate(tool_calls):
        tname = tc.get("tool", "")
        if not tname:
            continue
        if tname not in used_tools:
            used_tools.append(tname)
        args = tc.get("args") or {}
        raw_out = raw_outputs[idx] if idx < len(raw_outputs) else (raw_outputs[0] if len(raw_outputs) == 1 else None)
        failed, err_msg = _is_tool_failed(tc, raw_out)
        if failed:
            failed_tools.append(tname)
        else:
            succeeded_tools.append(tname)

        meta = TOOL_REGISTRY.get(tname)
        if not meta:
            continue

        ds_list = _extract_datasets_for_tool(tname, args, raw_out)
        for ds in ds_list:
            if ds not in used_datasets:
                used_datasets.append(ds)

        is_precomp_tool = meta["execution_mode"] == "precomputed"
        tool_pillars = [p for p in meta.get("pillars", []) if p in BUSINESS_PILLARS]
        arg_summary = ", ".join(f"{k.replace('_', ' ')}: {v}" for k, v in args.items() if v not in (None, "", [], {})) or "Default scope"

        dynamic_fm_entries: list[dict[str, Any]] = []
        if tname == "run_financial_chain" and isinstance(raw_out, dict):
            for em in raw_out.get("executed_models") or []:
                fid = em.get("id")
                if fid in MODELS_REGISTRY:
                    dynamic_fm_entries.append((fid, em))
        elif tname == "run_financial_model" and isinstance(raw_out, dict) and raw_out.get("status") == "ok":
            fid = raw_out.get("model_id")
            if fid in MODELS_REGISTRY:
                dynamic_fm_entries.append((fid, {
                    "id": fid,
                    "name": raw_out.get("name", MODELS_REGISTRY[fid]["name"]),
                    "inputs": raw_out.get("inputs_used", {}),
                    "assumptions": raw_out.get("assumptions_used", {}),
                    "output_summary": ", ".join(f"{k}={v}" for k, v in raw_out.items() if k not in ("model_id", "name", "category", "level", "pillars", "model_type", "method", "status", "assumptions_used", "inputs_used") and not isinstance(v, (list, dict)))[:120],
                }))

        for fid, em in dynamic_fm_entries:
            mdef = MODELS_REGISTRY[fid]
            inp_str = ", ".join(f"{k}: {v}" for k, v in (em.get("inputs") or {}).items()) or arg_summary
            ass_str = "; ".join(f"{k}: {v}" for k, v in (em.get("assumptions") or {}).items()) or assump_summary
            model_execs[fid] = {
                "id": fid,
                "name": mdef["name"],
                "type": mdef["type"],
                "why_chosen": mdef["why_chosen"],
                "what_it_did": mdef["what_it_did"],
                "is_precomputed": False,
                "pillars": [p for p in mdef["pillars"] if p in BUSINESS_PILLARS],
                "tools": [tname],
                "inputs": inp_str,
                "assumptions": ass_str,
                "output_summary": em.get("output_summary", ""),
                "failed": False,
                "error": "",
                "feeds": [],
                "receives_from": [],
            }

        for mid in meta["models"]:
            mdef = MODELS_REGISTRY[mid]
            scoped_pillars = [p for p in mdef["pillars"] if p in tool_pillars] or tool_pillars
            if mid not in model_execs:
                model_execs[mid] = {
                    "id": mid,
                    "name": mdef["name"],
                    "type": mdef["type"],
                    "why_chosen": mdef["why_chosen"],
                    "what_it_did": mdef["what_it_did"],
                    "is_precomputed": mdef["execution_mode"] == "precomputed" or is_precomp_tool,
                    "pillars": scoped_pillars,
                    "tools": [],
                    "inputs": arg_summary,
                    "assumptions": assump_summary if not failed else "Not available",
                    "failed": failed,
                    "error": err_msg,
                    "feeds": mdef["feeds"],
                    "receives_from": mdef["receives_from"],
                }
            entry = model_execs[mid]
            if tname not in entry["tools"]:
                entry["tools"].append(tname)
            if not failed and entry["failed"]:
                entry["failed"] = False
                entry["assumptions"] = assump_summary

    params_str = _format_parameters(tool_calls)
    step2 = _extract_step2_check(raw_outputs, failed_tools, tool_calls)

    if not model_execs:
        status = "failed" if failed_tools else "no_tools"
        return {
            "all_pillars": list(BUSINESS_PILLARS),
            "pillars": [],
            "models": [],
            "datasets": used_datasets,
            "tools": used_tools,
            "status": status,
            "steps": {
                "step1_receive": {"request": full_question, "parameters": params_str, "datasets": used_datasets},
                "step2_check": step2,
                "step3_identify": {"pillars": [], "models": []},
                "step4_analyse": {"models": [], "sequence": "", "scenarios": []},
                "step5_recommend": ["Tool execution failed; no valid recommendation produced."],
                "step6_review": {"fixed_note": STEP6_FIXED_TEXT, "assumptions": ["Not available"]},
            },
            "basis_of_selection": {
                "pillars": ["No business pillar applies because tool execution failed."],
                "models": ["No model completed successfully for this request."],
            },
        }

    active_pillar_set: set[str] = set()
    for tname in used_tools:
        for p in TOOL_REGISTRY.get(tname, {}).get("pillars", []):
            if p in BUSINESS_PILLARS:
                active_pillar_set.add(p)
    for me in model_execs.values():
        for p in me["pillars"]:
            if p in BUSINESS_PILLARS:
                active_pillar_set.add(p)
    active_pillars = [p for p in BUSINESS_PILLARS if p in active_pillar_set]

    step3_models = [{"name": me["name"], "type": me["type"]} for me in model_execs.values()]
    step4_models = []
    for me in model_execs.values():
        step4_models.append({
            "name": me["name"],
            "tools": me["tools"],
            "inputs": "Not available" if me["failed"] else me["inputs"],
            "assumptions": me["assumptions"],
            "output": me.get("output_summary", ""),
            "note": "Retrieved stored results" if me["is_precomputed"] and not me["failed"] else ("Execution failed" if me["failed"] else ""),
        })

    seq_text = _build_model_sequence(model_execs)
    if not seq_text:
        for ro in raw_outputs:
            if isinstance(ro, dict) and ro.get("chain_sequence"):
                seq_text = "; ".join(str(s) for s in ro["chain_sequence"][:4])
                break
    scenarios = _extract_scenarios(raw_outputs)
    step5_recs = _extract_step5_recommendations(raw_outputs, answer, failed_tools, succeeded_tools)

    basis_pillars = [
        {"name": p, "reason": _pillar_specific_reason(p, params_str, step5_recs)}
        for p in active_pillars
    ]

    basis_models: list[dict[str, str]] = []
    for me in model_execs.values():
        if me["failed"]:
            reason = cap_words(f"{me['why_chosen']}; execution failed before completion.", 16)
        elif me["is_precomputed"]:
            reason = cap_words(f"{me['why_chosen']}; retrieved stored results.", 16)
        else:
            reason = cap_words(f"{me['why_chosen']}; {me['what_it_did']}.", 16)
        basis_models.append({"name": me["name"], "reason": reason})

    if seq_text:
        basis_models.append({"name": "Model Sequence", "reason": seq_text})

    status = "failed" if (failed_tools and not succeeded_tools) else ("partial_failure" if failed_tools else "ok")

    return {
        "all_pillars": list(BUSINESS_PILLARS),
        "pillars": active_pillars,
        "models": [me["name"] for me in model_execs.values()],
        "datasets": used_datasets,
        "tools": used_tools,
        "status": status,
        "steps": {
            "step1_receive": {
                "request": full_question,
                "parameters": params_str,
                "datasets": used_datasets,
            },
            "step2_check": step2,
            "step3_identify": {
                "pillars": active_pillars,
                "models": step3_models,
            },
            "step4_analyse": {
                "models": step4_models,
                "sequence": seq_text,
                "scenarios": scenarios,
            },
            "step5_recommend": step5_recs,
            "step6_review": {
                "fixed_note": STEP6_FIXED_TEXT,
                "assumptions": assumptions_list,
            },
        },
        "basis_of_selection": {
            "pillars": basis_pillars,
            "models": basis_models,
        },
    }

"""Single authoritative taxonomy and dynamic derivation builder for APIIC AquaPlan.

Defines the fixed 6 Business Pillars, 7 Model Types, all named Models, and all 33 Tools
in one place, and builds per-request derivation explanations grounded in actual tool execution.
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


def cap_words(text: str, max_words: int = 25) -> str:
    """Ensure formal, concise text within max_words."""
    cleaned = " ".join(str(text or "").split()).strip()
    if not cleaned:
        return "Not available."
    words = cleaned.split(" ")
    if len(words) <= max_words:
        return cleaned
    trimmed = " ".join(words[:max_words]).rstrip(",;:")
    if not trimmed.endswith((".", "!", "?")):
        trimmed += "."
    return trimmed


# Single registry of all named models mapped to the fixed 7 Model Types and 6 Business Pillars
MODELS_REGISTRY: dict[str, dict[str, Any]] = {
    "M1_DEMAND_FORECAST": {
        "name": "Demand Forecasting Model (M1)",
        "type": "Forecasting",
        "pillars": ["Business Development", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M2_SOURCE_AVAILABILITY", "M5_INFRA_CAPEX", "M6_OPERATING_COST"],
        "receives_from": [],
        "default_method": "Projects estate water demand (MLD) across horizon years and growth scenarios.",
    },
    "M2_SOURCE_AVAILABILITY": {
        "name": "Source Availability Model (M2)",
        "type": "Optimization",
        "pillars": ["Operational Efficiency", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M3_GIS_DISTANCE", "M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M1_DEMAND_FORECAST"],
        "default_method": "Evaluates available reservoir, canal, and STP yields against estate demand.",
    },
    "M3_GIS_DISTANCE": {
        "name": "GIS & Distance Model (M3)",
        "type": "GIS-based",
        "pillars": ["Cost Optimization", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": ["M4_ELEVATION_ENERGY", "M5_INFRA_CAPEX"],
        "receives_from": ["M2_SOURCE_AVAILABILITY"],
        "default_method": "Computes source-to-estate pipeline distances and routing corridors.",
    },
    "M4_ELEVATION_ENERGY": {
        "name": "Elevation & Energy Model (M4)",
        "type": "Optimization",
        "pillars": ["Cost Optimization", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": ["M6_OPERATING_COST"],
        "receives_from": ["M3_GIS_DISTANCE"],
        "default_method": "Calculates pumping head and terrain energy factors along supply routes.",
    },
    "M5_INFRA_CAPEX": {
        "name": "Infrastructure Investment Model (M5)",
        "type": "Financial",
        "pillars": ["Financial Modelling and Planning", "Cost Optimization"],
        "execution_mode": "computed",
        "feeds": ["M7_REVENUE_RECOVERY", "M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M1_DEMAND_FORECAST", "M3_GIS_DISTANCE"],
        "default_method": "Estimates pipeline, treatment, and intake capital expenditure (CAPEX).",
    },
    "M6_OPERATING_COST": {
        "name": "Operating Cost Model (M6)",
        "type": "Financial",
        "pillars": ["Cost Optimization", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M7_REVENUE_RECOVERY", "M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M1_DEMAND_FORECAST", "M4_ELEVATION_ENERGY"],
        "default_method": "Computes annual pumping, treatment, and conveyance OPEX.",
    },
    "M7_REVENUE_RECOVERY": {
        "name": "Revenue & Cost Recovery Model (M7)",
        "type": "Financial",
        "pillars": ["Revenue Augmentation", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": ["M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M5_INFRA_CAPEX", "M6_OPERATING_COST"],
        "default_method": "Calculates tariff revenue, cost-recovery ratio, and simple payback period.",
    },
    "M8_SOURCE_PRIORITIZATION": {
        "name": "Source Prioritisation & Scenario Model (M8)",
        "type": "Optimization",
        "pillars": ["Financial Modelling and Planning", "Cost Optimization", "Revenue Augmentation"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": ["M2_SOURCE_AVAILABILITY", "M5_INFRA_CAPEX", "M6_OPERATING_COST", "M7_REVENUE_RECOVERY"],
        "default_method": "Ranks supply and reuse scenarios by net revenue, CAPEX, and reliability.",
    },
    "M_WHATIF_OVERRIDE": {
        "name": "Scenario Sensitivity & What-If Model",
        "type": "Financial",
        "pillars": ["Financial Modelling and Planning", "Revenue Augmentation"],
        "execution_mode": "computed",
        "feeds": ["M8_SOURCE_PRIORITIZATION"],
        "receives_from": ["M7_REVENUE_RECOVERY"],
        "default_method": "Applies tariff, demand, or collection overrides and recalculates scenario rankings.",
    },
    "M_DATA_VALIDATION": {
        "name": "Data Completeness & Range Rules",
        "type": "Rules-based",
        "pillars": ["Operational Efficiency", "Performance Monitoring"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Checks GPS coordinates, missing capacities, and tariff bounds across datasets.",
    },
    "M_INVESTOR_SUITABILITY": {
        "name": "Land & Water Suitability Rules",
        "type": "Rules-based",
        "pillars": ["Business Development", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": ["M_INCREMENTAL_CAPEX"],
        "receives_from": [],
        "default_method": "Filters industrial estates meeting required acreage and live water availability.",
    },
    "M_INCREMENTAL_CAPEX": {
        "name": "Incremental Investor CAPEX Model",
        "type": "Financial",
        "pillars": ["Business Development", "Financial Modelling and Planning"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": ["M_INVESTOR_SUITABILITY"],
        "default_method": "Estimates incremental water infrastructure CAPEX for matched investor requests.",
    },
    "M_REVENUE_ARREARS": {
        "name": "Billing Recovery & Asset Utilisation Model",
        "type": "Predictive",
        "pillars": ["Revenue Augmentation", "Performance Monitoring"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Identifies collection gaps, unpaid water bills, and underused capacity.",
    },
    "M_PROJECT_MONITORING": {
        "name": "Schedule & CAPEX Overrun Risk Model",
        "type": "Predictive",
        "pillars": ["Performance Monitoring", "Cost Optimization"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Flags delayed water projects and capital cost overrun variances.",
    },
    "M_DATASET_AGGREGATION": {
        "name": "Dynamic Dataset Aggregation & Ranking",
        "type": "Optimization",
        "pillars": ["Performance Monitoring", "Financial Modelling and Planning", "Cost Optimization"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Filters, groups, and ranks records across active operational datasets.",
    },
    "M_ESTATE_360_JOIN": {
        "name": "360-Degree Cross-Dataset Estate Join",
        "type": "GIS-based",
        "pillars": ["Business Development", "Operational Efficiency", "Revenue Augmentation", "Performance Monitoring"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Joins demand, routes, water quality, land, billing, and progress per estate.",
    },
    "M_RECONCILIATION": {
        "name": "Cross-Source Reconciliation Rules",
        "type": "Rules-based",
        "pillars": ["Performance Monitoring", "Operational Efficiency"],
        "execution_mode": "computed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Compares strategy deck baselines against operational dataset figures.",
    },
    "M_PRECOMPUTED_RETRIEVAL": {
        "name": "Stored Benchmark & Policy Lookup",
        "type": "Rules-based",
        "pillars": ["Financial Modelling and Planning", "Operational Efficiency"],
        "execution_mode": "precomputed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Retrieved precomputed results from stored benchmark and policy tables.",
    },
    "M_LANGUAGE_SEARCH": {
        "name": "Knowledge & Document Search Model",
        "type": "AI and Language",
        "pillars": ["Business Development", "Operational Efficiency", "Financial Modelling and Planning"],
        "execution_mode": "precomputed",
        "feeds": [],
        "receives_from": [],
        "default_method": "Retrieved precomputed results via keyword matching across verified knowledge tables.",
    },
}


# Single mapping of all 33 tools to Pillars, Models, Datasets, and execution mode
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
}


def _short_question_topic(question: str) -> str:
    q = " ".join(str(question or "").split()).strip()
    if not q:
        return "the user request"
    words = q.split(" ")
    if len(words) > 9:
        return " ".join(words[:9]) + "..."
    return q


def _is_tool_failed(tc: dict[str, Any], raw_out: Any) -> tuple[bool, str]:
    if isinstance(raw_out, dict) and raw_out.get("error"):
        return True, str(raw_out["error"])
    summary = tc.get("output_summary")
    if isinstance(summary, dict) and summary.get("error"):
        return True, str(summary["error"])
    if isinstance(summary, str) and summary.lower().startswith("error"):
        return True, summary
    return False, ""


def _summarize_args(args: dict[str, Any]) -> str:
    if not args:
        return "Default parameters"
    parts = []
    for k, v in args.items():
        if v in (None, "", [], {}):
            continue
        if isinstance(v, list):
            parts.append(f"{k}={len(v)} items")
        else:
            parts.append(f"{k}={v}")
    return ", ".join(parts[:4]) if parts else "Default parameters"


def _summarize_output(tc: dict[str, Any], raw_out: Any, is_precomputed: bool) -> str:
    summary = tc.get("output_summary")
    if isinstance(raw_out, dict):
        if "totals" in raw_out and isinstance(raw_out["totals"], dict):
            t = raw_out["totals"]
            bits = []
            if "total_demand_MLD" in t:
                bits.append(f"demand {t['total_demand_MLD']} MLD")
            if "total_capex_Cr" in t:
                bits.append(f"CAPEX ₹{t['total_capex_Cr']} Cr")
            if "total_opex_Cr_yr" in t:
                bits.append(f"OPEX ₹{t['total_opex_Cr_yr']} Cr/yr")
            if "overall_cost_recovery_ratio" in t:
                bits.append(f"recovery {t['overall_cost_recovery_ratio']}x")
            if bits:
                return ", ".join(bits)
        if "after_totals" in raw_out and isinstance(raw_out["after_totals"], dict):
            at = raw_out["after_totals"]
            return f"Updated recovery {at.get('overall_cost_recovery_ratio', 'N/A')}x, net ₹{at.get('net_revenue_Cr_yr', 'N/A')} Cr/yr"
        if "payback_years" in raw_out:
            return f"Payback {raw_out.get('payback_years')} yrs, net ₹{raw_out.get('annual_net_Cr_yr')} Cr/yr"
        if "adjusted_opex_cr_yr" in raw_out:
            return f"Adjusted OPEX ₹{raw_out['adjusted_opex_cr_yr']} Cr/yr"
        if "total_issues" in raw_out:
            return f"Flagged {raw_out['total_issues']} validation issues"
        if "recommended_estates" in raw_out:
            return f"Matched {len(raw_out['recommended_estates'])} estates"
        if "districts_with_deficit_count" in raw_out:
            return f"{raw_out['districts_with_deficit_count']} deficit districts"
        if "count" in raw_out:
            return f"{raw_out['count']} records returned"
        if "matches" in raw_out and isinstance(raw_out["matches"], list):
            return f"{len(raw_out['matches'])} matching records"
    if isinstance(summary, dict):
        items = [f"{k}={v}" for k, v in list(summary.items())[:3]]
        return ", ".join(items)
    if summary not in (None, ""):
        return f"Result: {summary}"
    return "Retrieved stored records" if is_precomputed else "Completed model run"


def _extract_assumptions(raw_out: Any, args: dict[str, Any], calculations: list[dict[str, Any]]) -> str:
    bits = []
    if isinstance(raw_out, dict):
        a = raw_out.get("assumptions")
        if isinstance(a, dict) and a:
            for k in ("fresh_tariff_Rs_per_kL", "reuse_tariff_Rs_per_kL", "collection_efficiency", "discount_rate"):
                if k in a:
                    bits.append(f"{k.replace('_', ' ')}: {a[k]}")
            if not bits:
                for k, v in list(a.items())[:3]:
                    bits.append(f"{k}: {v}")
        if not bits and "assumptions" in raw_out and isinstance(raw_out["assumptions"], list) and raw_out["assumptions"]:
            bits.append(str(raw_out["assumptions"][0]))
    if not bits and calculations:
        for c in calculations:
            for inp in c.get("inputs", []):
                if str(inp.get("type", "")).lower() == "assumption":
                    bits.append(f"{inp.get('name')}: {inp.get('value')}")
            if bits:
                break
    if not bits and isinstance(args, dict):
        for k in ("year", "scenario", "reuse_tariff", "tariff_rs_per_kl"):
            if k in args and args[k] not in (None, ""):
                bits.append(f"{k}: {args[k]}")
    if not bits:
        return "Not available."
    return cap_words("; ".join(bits[:3]), 25)


def _extract_datasets_for_tool(tool_name: str, args: dict[str, Any], raw_out: Any, refs: list[dict[str, Any]]) -> list[str]:
    base = list(TOOL_REGISTRY.get(tool_name, {}).get("datasets", []))
    # If specific dataset was queried in analyze_dataset_metrics or source_refs exist, prefer concrete filenames
    concrete = []
    if isinstance(args, dict) and args.get("dataset"):
        concrete.append(str(args["dataset"]))
    if isinstance(raw_out, dict) and isinstance(raw_out.get("source_refs"), list):
        for r in raw_out["source_refs"]:
            ds = r.get("dataset")
            if ds and ds not in concrete:
                concrete.append(ds)
    if concrete:
        return concrete[:6]
    return base[:6]


def build_decision_flow(
    question: str,
    tool_calls: list[dict[str, Any]] | None = None,
    raw_outputs: list[Any] | None = None,
    calculations: list[dict[str, Any]] | None = None,
    source_refs: list[dict[str, Any]] | None = None,
    mode: str = "",
) -> dict[str, Any]:
    """Build dynamic, per-request derivation structure using the fixed taxonomy."""
    tool_calls = tool_calls or []
    raw_outputs = raw_outputs or []
    calculations = calculations or []
    source_refs = source_refs or []

    # 1. Scope guard or no-tool cases
    if mode == "scope_guard":
        return {
            "all_pillars": list(BUSINESS_PILLARS),
            "pillars": [],
            "models": [],
            "datasets": [],
            "tools": [],
            "status": "scope_guard",
            "status_note": cap_words("Out-of-scope query; no business pillars, models, or datasets were applied."),
            "flow_strip": {
                "question": _short_question_topic(question),
                "pillars": [],
                "models": [],
                "tools": [],
                "datasets": [],
                "answer_summary": "Out-of-scope response",
            },
            "pillar_cards": [],
        }

    if not tool_calls:
        return {
            "all_pillars": list(BUSINESS_PILLARS),
            "pillars": [],
            "models": [],
            "datasets": [],
            "tools": [],
            "status": "no_tools",
            "status_note": cap_words("No tools were executed; no analytical pillars, models, or datasets apply."),
            "flow_strip": {
                "question": _short_question_topic(question),
                "pillars": [],
                "models": [],
                "tools": [],
                "datasets": [],
                "answer_summary": "Direct response without tool execution",
            },
            "pillar_cards": [],
        }

    # 2. Inspect actual tool calls and raw outputs
    used_tools: list[str] = []
    used_datasets: list[str] = []
    model_execs: dict[str, dict[str, Any]] = {}
    failed_tools: list[str] = []
    succeeded_tools: list[str] = []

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

        ds_list = _extract_datasets_for_tool(tname, args, raw_out, source_refs)
        for ds in ds_list:
            if ds not in used_datasets:
                used_datasets.append(ds)

        assump_str = _extract_assumptions(raw_out, args, calculations)
        args_str = _summarize_args(args)
        is_precomp_tool = meta["execution_mode"] == "precomputed"
        out_str = f"Failed: {err_msg}" if failed else _summarize_output(tc, raw_out, is_precomp_tool)

        tool_pillars = [p for p in meta.get("pillars", []) if p in BUSINESS_PILLARS]
        for mid in meta["models"]:
            mdef = MODELS_REGISTRY[mid]
            scoped_pillars = [p for p in mdef["pillars"] if p in tool_pillars] if tool_pillars else [p for p in mdef["pillars"] if p in BUSINESS_PILLARS]
            if not scoped_pillars:
                scoped_pillars = tool_pillars or [p for p in mdef["pillars"] if p in BUSINESS_PILLARS]
            if mid not in model_execs:
                model_execs[mid] = {
                    "id": mid,
                    "name": mdef["name"],
                    "type": mdef["type"],
                    "pillars": scoped_pillars,
                    "tools": [],
                    "datasets": [],
                    "inputs": args_str,
                    "method": "Retrieved precomputed results from stored tables." if mdef["execution_mode"] == "precomputed" or is_precomp_tool else mdef["default_method"],
                    "output": out_str,
                    "assumptions": assump_str if not failed else "Not available.",
                    "failed": failed,
                    "feeds": mdef["feeds"],
                    "receives_from": mdef["receives_from"],
                }
            entry = model_execs[mid]
            if tname not in entry["tools"]:
                entry["tools"].append(tname)
            for ds in ds_list:
                if ds not in entry["datasets"]:
                    entry["datasets"].append(ds)
            if not failed and entry["failed"]:
                entry["failed"] = False
                entry["output"] = out_str
                entry["assumptions"] = assump_str

    # Handle case where all called tools failed or were unknown
    if not model_execs:
        status = "failed" if failed_tools else "no_tools"
        note = (
            f"Executed tool(s) ({', '.join(failed_tools)}) failed; no valid model outputs were produced."
            if failed_tools
            else "Called tool(s) did not map to an analytical pillar or model."
        )
        return {
            "all_pillars": list(BUSINESS_PILLARS),
            "pillars": [],
            "models": [],
            "datasets": used_datasets,
            "tools": used_tools,
            "status": status,
            "status_note": cap_words(note),
            "flow_strip": {
                "question": _short_question_topic(question),
                "pillars": [],
                "models": [],
                "tools": used_tools,
                "datasets": used_datasets,
                "answer_summary": "Tool execution failed" if failed_tools else "No model applied",
            },
            "pillar_cards": [],
        }

    # 3. Determine active pillars strictly from executed tools/models in canonical order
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

    # 4. Build Model cards with sequence links among actually executed models
    executed_mids = list(model_execs.keys())
    model_cards_by_id: dict[str, dict[str, Any]] = {}
    q_topic = _short_question_topic(question)

    for mid, me in model_execs.items():
        upstream_used = [MODELS_REGISTRY[u]["name"] for u in me["receives_from"] if u in model_execs]
        downstream_used = [MODELS_REGISTRY[d]["name"] for d in me["feeds"] if d in model_execs]
        seq_parts = []
        if upstream_used:
            seq_parts.append("From " + ", ".join(upstream_used[:2]))
        if downstream_used:
            seq_parts.append("Feeds " + ", ".join(downstream_used[:2]))
        sequence_text = " -> ".join(seq_parts) if seq_parts else ""

        why_text = (
            f"Failed during execution for {q_topic}."
            if me["failed"]
            else f"Selected via {', '.join(me['tools'])} to address {q_topic}."
        )
        model_cards_by_id[mid] = {
            "id": mid,
            "name": me["name"],
            "type": me["type"],
            "pillars": me["pillars"],
            "why": cap_words(why_text),
            "inputs": cap_words("Not available." if me["failed"] else me["inputs"]),
            "method": cap_words("Tool failed before completing calculation." if me["failed"] else me["method"]),
            "output": cap_words(me["output"]),
            "tools": me["tools"],
            "datasets": me["datasets"] or ["Not available"],
            "assumptions": cap_words(me["assumptions"]),
            "sequence": cap_words(sequence_text) if sequence_text else "",
            "failed": me["failed"],
        }

    # 5. Assign each model card to its primary active pillar (avoiding duplicate full cards)
    assigned_models: dict[str, list[dict[str, Any]]] = {p: [] for p in active_pillars}
    linked_models: dict[str, list[str]] = {p: [] for p in active_pillars}
    for mid in executed_mids:
        mc = model_cards_by_id[mid]
        matching_pillars = [p for p in active_pillars if p in mc["pillars"]]
        if not matching_pillars:
            matching_pillars = [active_pillars[0]]
        primary = matching_pillars[0]
        assigned_models[primary].append(mc)
        for sec in matching_pillars[1:]:
            linked_models[sec].append(mc["name"])

    # 6. Build numbered Pillar cards with dynamic Why & How (<= 25 words each)
    pillar_cards = []
    for idx, pname in enumerate(active_pillars, start=1):
        p_models = assigned_models[pname]
        p_model_names = [m["name"] for m in p_models] + linked_models[pname]
        p_tools = []
        for tname in used_tools:
            if pname in TOOL_REGISTRY.get(tname, {}).get("pillars", []) and tname not in p_tools:
                p_tools.append(tname)
        p_outputs = [m["output"] for m in p_models if not m["failed"] and m["output"] != "Not available."]

        why_p = f"Required to evaluate {pname.lower()} for {q_topic}."
        if failed_tools and not succeeded_tools:
            how_p = f"Invoked {', '.join(p_tools or used_tools)}, which failed before producing outputs."
        elif p_outputs:
            how_p = f"Applied {', '.join(p_model_names[:2])} to produce {p_outputs[0].rstrip('.')}."
        else:
            how_p = f"Applied {', '.join(p_model_names[:2] or p_tools)} using {', '.join(used_datasets[:2] or ['verified records'])}."

        pillar_cards.append({
            "number": idx,
            "name": pname,
            "why": cap_words(why_p),
            "how": cap_words(how_p),
            "models": p_models,
            "linked_models": linked_models[pname],
        })

    if failed_tools and not succeeded_tools:
        status = "failed"
        status_note = cap_words(f"Tool execution failed ({', '.join(failed_tools)}); no valid outputs produced.")
    elif failed_tools and succeeded_tools:
        status = "partial_failure"
        status_note = cap_words(f"Partial failure: {', '.join(failed_tools)} failed while other tools succeeded.")
    else:
        status = "ok"
        status_note = ""

    model_names_ordered = [model_cards_by_id[m]["name"] for m in executed_mids]
    first_valid_out = next((model_cards_by_id[m]["output"] for m in executed_mids if not model_cards_by_id[m]["failed"]), "Brief generated")

    return {
        "all_pillars": list(BUSINESS_PILLARS),
        "pillars": active_pillars,
        "models": model_names_ordered,
        "datasets": used_datasets,
        "tools": used_tools,
        "status": status,
        "status_note": status_note,
        "flow_strip": {
            "question": _short_question_topic(question),
            "pillars": active_pillars,
            "models": model_names_ordered,
            "tools": used_tools,
            "datasets": used_datasets,
            "answer_summary": cap_words(first_valid_out, 12),
        },
        "pillar_cards": pillar_cards,
    }

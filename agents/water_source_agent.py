"""
Water Source and Infrastructure Planning Agent (Pilot).
Implements the full 6-step workflow:
1. Receive information (load CSV datasets)
2. Check the data (Data Quality Report with severity & department to confirm)
3. Identify decision & models (pillar + 9-model chain)
4. Analyse options (run chain + scenario comparison)
5. Generate recommendations (ranked options, gaps, calculation trail)
6. Review and update (what-if overrides + persistent change log)
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pandas as pd

from agents.base_agent import BaseAgent
from models.config_loader import DATA_DIR, load_parameters
from models.demand_forecasting import forecast_demand
from models.elevation_energy import compute_elevation_factor
from models.infrastructure_capex import compute_capex
from models.operating_cost import compute_opex
from models.revenue_recovery import compute_revenue_and_recovery
from models.source_prioritization import prioritize_and_select_sources
from models.scenario_assessment import assess_and_rank_scenarios

CORE_ESTATES = ["EST_SRICITY", "EST_ORVAKAL", "EST_KOPPARTHY", "EST_NAIDUPETA", "EST_HINDUPUR"]


class WaterSourceAgent(BaseAgent):
    agent_id = "water_source_agent"
    name = "Water Source and Infrastructure Planning Agent"
    pillars = [
        "Financial Modelling and Planning",
        "Cost Optimization",
        "Revenue Augmentation",
        "Operational Efficiency",
    ]

    def __init__(self, data_dir: Path | None = None):
        self.data_dir = data_dir or DATA_DIR
        self.params = load_parameters()
        self.change_log: list[dict[str, Any]] = []

    def load_data(self) -> dict[str, pd.DataFrame]:
        """Step 1: Receive information from mock CSV datasets."""
        return {
            "estates": pd.read_csv(self.data_dir / "estates.csv"),
            "demand": pd.read_csv(self.data_dir / "demand.csv"),
            "sources": pd.read_csv(self.data_dir / "sources.csv"),
            "routes": pd.read_csv(self.data_dir / "routes.csv"),
            "groundwater": pd.read_csv(self.data_dir / "groundwater_quality.csv"),
            "cost_benchmarks": pd.read_csv(self.data_dir / "cost_benchmarks.csv"),
            "tariffs": pd.read_csv(self.data_dir / "tariffs.csv"),
            "priority_rules": pd.read_csv(self.data_dir / "priority_rules.csv"),
            "scenarios": pd.read_csv(self.data_dir / "alternative_scenarios.csv"),
        }

    def validate(self, data: dict[str, Any] | None = None) -> dict[str, Any]:
        """Step 2: Check completeness, consistency, unusual values."""
        dfs = data or self.load_data()
        rules = self.params["validation_rules"]
        issues: list[dict[str, Any]] = []

        # 1. Missing coordinates in estates.csv
        est_df = dfs["estates"]
        lat_min, lat_max = rules["lat_bounds"]
        lon_min, lon_max = rules["lon_bounds"]
        for _, r in est_df.iterrows():
            if pd.isna(r["lat"]) or pd.isna(r["lon"]):
                issues.append({
                    "dataset": "estates.csv",
                    "record": str(r["estate_id"]),
                    "issue": f"Missing coordinates for {r['name']} (lat={r['lat']}, lon={r['lon']})",
                    "severity": "HIGH",
                    "department": "APIIC GIS (AGILE 2.0)",
                    "action": "Fallback to route table distance; confirm coordinates before field survey.",
                })
            elif not (lat_min <= float(r["lat"]) <= lat_max and lon_min <= float(r["lon"]) <= lon_max):
                issues.append({
                    "dataset": "estates.csv",
                    "record": str(r["estate_id"]),
                    "issue": f"Coordinates out of Andhra Pradesh bounds for {r['name']}",
                    "severity": "MEDIUM",
                    "department": "APIIC GIS (AGILE 2.0)",
                    "action": "Verify WGS84 lat/lon.",
                })

        # 2. Negative or out-of-range demand in demand.csv
        dem_df = dfs["demand"]
        for _, r in dem_df.iterrows():
            val = float(r["demand_MLD"])
            if val < float(rules["min_demand_mld"]) or val > float(rules["max_demand_mld"]):
                issues.append({
                    "dataset": "demand.csv",
                    "record": f"{r['estate_id']} ({r['year']} {r['scenario']})",
                    "issue": f"Unusual demand value: {val} MLD (expected {rules['min_demand_mld']}-{rules['max_demand_mld']} MLD)",
                    "severity": "HIGH",
                    "department": "APIIC Engineering Department",
                    "action": "Exclude/clamp negative demand and confirm projected figure.",
                })

        # 3. Source available_MLD == 0 in sources.csv
        src_df = dfs["sources"]
        for _, r in src_df.iterrows():
            if float(r["available_MLD"]) <= 0:
                issues.append({
                    "dataset": "sources.csv",
                    "record": str(r["source_id"]),
                    "issue": f"Source '{r['name']}' has available_MLD = {r['available_MLD']}",
                    "severity": "MEDIUM",
                    "department": "Water Resources Dept / Municipal Authority",
                    "action": "Skipped during allocation; confirm if seasonal or decommissioned.",
                })

        # 4. Tariff outside plausible range in tariffs.csv
        tar_df = dfs["tariffs"]
        for _, r in tar_df.iterrows():
            tval = float(r["tariff_Rs_per_kL"])
            if tval < float(rules["min_tariff_rs_per_kl"]) or tval > float(rules["max_tariff_rs_per_kl"]):
                issues.append({
                    "dataset": "tariffs.csv",
                    "record": str(r["water_type"]),
                    "issue": f"Tariff ₹{tval}/kL outside plausible range (₹{rules['min_tariff_rs_per_kl']}-₹{rules['max_tariff_rs_per_kl']}/kL)",
                    "severity": "HIGH",
                    "department": "APIIC Finance & Tariff Cell",
                    "action": "Ignore erroneous row; use approved fresh (₹60/kL) and reuse (₹96/kL) tariffs.",
                })

        # 5. Missing route distances (handled via haversine fallback)
        rte_df = dfs["routes"]
        missing_dist = rte_df[rte_df["distance_km"].isna()]
        if not missing_dist.empty:
            issues.append({
                "dataset": "routes.csv",
                "record": f"{len(missing_dist)} route pairs",
                "issue": f"{len(missing_dist)} route(s) missing distance_km (e.g., {missing_dist.iloc[0]['source_id']} -> {missing_dist.iloc[0]['estate_id']})",
                "severity": "LOW",
                "department": "APIIC Engineering / GIS",
                "action": "Haversine straight-line fallback applied where coordinates exist; flagged as estimated.",
            })

        return {
            "data_status": "MOCK/ILLUSTRATIVE",
            "total_issues": len(issues),
            "high_severity": sum(1 for i in issues if i["severity"] == "HIGH"),
            "issues": issues,
            "proceed_note": "Analysis continues using validated/cleaned assumptions flagged above.",
        }

    def select_models(self, request: dict[str, Any] | None = None) -> list[str]:
        """Step 3: Return ordered model chain for water planning."""
        return [
            "M1_DEMAND_FORECAST",
            "M2_SOURCE_AVAILABILITY",
            "M3_GIS_DISTANCE",
            "M4_ELEVATION_ENERGY",
            "M5_INFRA_CAPEX",
            "M6_OPERATING_COST",
            "M7_REVENUE_RECOVERY",
            "M8_SOURCE_PRIORITIZATION",
            "M9_SCENARIO_ASSESSMENT",
        ]

    def run(self, chain: list[str] | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Step 4: Execute the full chained pipeline and scenario ranking."""
        p = params or {}
        year = int(p.get("year", 2027))
        scenario = str(p.get("scenario", "BAU"))
        estate_ids = p.get("estate_ids") or CORE_ESTATES
        overrides = p.get("overrides") or {}
        weights_override = p.get("weights_override")

        dfs = self.load_data()
        dq_report = self.validate(dfs)

        estates_df = dfs["estates"]
        demand_df = dfs["demand"]
        sources_df = dfs["sources"].copy()
        routes_df = dfs["routes"].copy()
        tariffs_df = dfs["tariffs"]
        priority_df = dfs["priority_rules"]
        scenarios_df = dfs["scenarios"]

        # Apply official overrides (what-if assumptions)
        fresh_tariff = float(overrides.get("fresh_tariff", self.params["revenue"]["fresh_tariff_rs_per_kl"]))
        reuse_tariff = float(overrides.get("reuse_tariff", self.params["revenue"]["reuse_tariff_rs_per_kl"]))
        collection_eff = float(overrides.get("collection_efficiency", self.params["revenue"]["collection_efficiency"]))
        pipeline_cost = float(overrides.get("pipeline_cost_cr_per_km", self.params["capex"]["pipeline_cost_cr_per_km"]))
        base_opex_override = overrides.get("base_opex_per_mld")
        demand_overrides = overrides.get("demand_overrides", {})
        demand_multiplier = float(overrides.get("demand_multiplier", 1.0))
        source_avail_overrides = overrides.get("source_availability_overrides", {})
        distance_overrides = overrides.get("distance_overrides", {})

        for sid, new_avail in source_avail_overrides.items():
            sources_df.loc[sources_df["source_id"] == sid, "available_MLD"] = float(new_avail)

        for key, new_dist in distance_overrides.items():
            if "|" in key:
                sid, eid = key.split("|", 1)
                routes_df.loc[(routes_df["source_id"] == sid) & (routes_df["estate_id"] == eid), "distance_km"] = float(new_dist)

        # Shared pool of available water across estates
        remaining_pool = {str(r["source_id"]): float(r["available_MLD"]) for _, r in sources_df.iterrows()}

        estate_assessments = []
        line_items = []
        calculation_trail = []

        for eid in estate_ids:
            est_row = estates_df[estates_df["estate_id"] == eid]
            if est_row.empty:
                continue
            est_name = str(est_row.iloc[0]["name"])
            district = str(est_row.iloc[0]["district"])

            # 1. Demand Forecasting
            d_ov = demand_overrides.get(eid)
            dem_res = forecast_demand(
                demand_df=demand_df,
                estate_id=eid,
                year=year,
                scenario=scenario,
                demand_override_mld=d_ov,
                params=self.params,
            )
            estate_demand = round(max(0.0, dem_res["demand_MLD"] * demand_multiplier), 2)
            calculation_trail.append(f"[{est_name}] {dem_res['model_id']}: {dem_res['formula']}" + (f" x {demand_multiplier} = {estate_demand} MLD" if demand_multiplier != 1.0 else ""))

            # 2 & 3 & 8. Source Prioritization, Availability, GIS/Distance
            sel_res = prioritize_and_select_sources(
                estate_id=eid,
                estate_demand_mld=estate_demand,
                sources_df=sources_df,
                routes_df=routes_df,
                estates_df=estates_df,
                priority_df=priority_df,
                remaining_source_pool=remaining_pool,
                params=self.params,
            )

            est_capex = 0.0
            est_opex = 0.0
            est_rev = 0.0
            for alloc in sel_res["allocations"]:
                # 4. Elevation and Energy
                elev_res = compute_elevation_factor(alloc["elevation_diff_m"], params=self.params)
                # 5. Infrastructure CAPEX
                capex_res = compute_capex(
                    distance_km=alloc["distance_km"],
                    existing_infra=alloc["existing_infra"],
                    pipeline_cost_cr_per_km=pipeline_cost,
                    params=self.params,
                )
                # 6. Operating Cost
                b_opex = float(base_opex_override) if base_opex_override is not None else alloc["base_opex_cr_per_mld"]
                opex_res = compute_opex(
                    flow_mld=alloc["supplied_MLD"],
                    distance_factor=alloc["distance_factor"],
                    elevation_factor=elev_res["elevation_factor"],
                    base_opex_per_mld=b_opex,
                    params=self.params,
                )
                # 7. Revenue & Cost Recovery
                is_reuse = alloc["source_type"].upper() == "STP"
                tariff_used = reuse_tariff if is_reuse else fresh_tariff
                rev_res = compute_revenue_and_recovery(
                    flow_mld=alloc["supplied_MLD"],
                    tariff_per_kl=tariff_used,
                    collection_efficiency=collection_eff,
                    opex_cr_yr=opex_res["opex_Cr_yr"],
                    params=self.params,
                )

                est_capex += capex_res["capex_Cr"]
                est_opex += opex_res["opex_Cr_yr"]
                est_rev += rev_res["revenue_Cr_yr"]

                line_items.append({
                    "estate_id": eid,
                    "estate_name": est_name,
                    "district": district,
                    "demand_MLD": estate_demand,
                    "source_id": alloc["source_id"],
                    "source_name": alloc["source_name"],
                    "source_type": alloc["source_type"],
                    "share_pct": alloc["share_pct"],
                    "supplied_MLD": alloc["supplied_MLD"],
                    "distance_km": alloc["distance_km"],
                    "distance_estimated": alloc["distance_estimated"],
                    "distance_factor": alloc["distance_factor"],
                    "elevation_diff_m": alloc["elevation_diff_m"],
                    "elevation_factor": elev_res["elevation_factor"],
                    "existing_infra": alloc["existing_infra"],
                    "capex_Cr": capex_res["capex_Cr"],
                    "capex_status": capex_res["status_label"],
                    "opex_Cr_yr": opex_res["opex_Cr_yr"],
                    "tariff_Rs_per_kL": tariff_used,
                    "revenue_Cr_yr": rev_res["revenue_Cr_yr"],
                    "cost_recovery_ratio": rev_res["cost_recovery_ratio"],
                })

                calculation_trail.append(
                    f"[{est_name} <- {alloc['source_name']}] "
                    f"CAPEX: {capex_res['formula']} | OPEX: {opex_res['formula']} | REV: {rev_res['formula']}"
                )

            estate_assessments.append({
                "estate_id": eid,
                "estate_name": est_name,
                "district": district,
                "lat": float(est_row.iloc[0]["lat"]) if pd.notna(est_row.iloc[0]["lat"]) else None,
                "lon": float(est_row.iloc[0]["lon"]) if pd.notna(est_row.iloc[0]["lon"]) else None,
                "demand_MLD": estate_demand,
                "total_supplied_MLD": sel_res["total_supplied_MLD"],
                "unmet_gap_MLD": sel_res["unmet_gap_MLD"],
                "priority_intervention": sel_res["unmet_gap_MLD"] > 0.1 or any(a["existing_infra"] == "N" for a in sel_res["allocations"]),
                "capex_Cr": round(est_capex, 1),
                "opex_Cr_yr": round(est_opex, 1),
                "revenue_Cr_yr": round(est_rev, 2),
                "cost_recovery_ratio": round(est_rev / est_opex, 2) if est_opex > 0 else None,
                "allocations": sel_res["allocations"],
            })

        # 9. Scenario Assessment & Ranking
        scen_res = assess_and_rank_scenarios(
            scenarios_df=scenarios_df,
            weights_override=weights_override,
            reuse_tariff_rs_per_kl=reuse_tariff,
            baseline_reuse_tariff=float(self.params["revenue"]["reuse_tariff_rs_per_kl"]),
        )

        totals = {
            "total_demand_MLD": round(sum(e["demand_MLD"] for e in estate_assessments), 1),
            "total_supplied_MLD": round(sum(e["total_supplied_MLD"] for e in estate_assessments), 1),
            "total_unmet_gap_MLD": round(sum(e["unmet_gap_MLD"] for e in estate_assessments), 1),
            "total_capex_Cr": round(sum(e["capex_Cr"] for e in estate_assessments), 1),
            "total_opex_Cr_yr": round(sum(e["opex_Cr_yr"] for e in estate_assessments), 1),
            "total_revenue_Cr_yr": round(sum(e["revenue_Cr_yr"] for e in estate_assessments), 2),
        }
        totals["overall_cost_recovery_ratio"] = (
            round(totals["total_revenue_Cr_yr"] / totals["total_opex_Cr_yr"], 2)
            if totals["total_opex_Cr_yr"] > 0
            else None
        )

        return {
            "banner": "Decision-support output only. Approval rests with authorised APIIC officials. Data shown is MOCK/ILLUSTRATIVE.",
            "year": year,
            "scenario": scenario,
            "estate_ids": estate_ids,
            "assumptions": {
                "fresh_tariff_Rs_per_kL": fresh_tariff,
                "reuse_tariff_Rs_per_kL": reuse_tariff,
                "collection_efficiency": collection_eff,
                "pipeline_cost_Cr_per_km": pipeline_cost,
                "infrastructure_uplift": self.params["capex"]["infrastructure_uplift_factor"],
                "demand_multiplier": demand_multiplier,
            },
            "data_quality_report": dq_report,
            "estate_assessments": estate_assessments,
            "line_items": line_items,
            "totals": totals,
            "scenario_ranking": scen_res,
            "calculation_trail": calculation_trail,
            "change_log": list(self.change_log),
        }

    def what_if(
        self,
        base_params: dict[str, Any],
        new_overrides: dict[str, Any],
        who: str = "APIIC Official",
    ) -> dict[str, Any]:
        """Step 6: Rerun with changed assumptions, log changes, and return before/after + rank change."""
        before = self.run(params=base_params)
        merged_params = dict(base_params)
        merged_overrides = dict(base_params.get("overrides") or {})

        now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
        for k, new_val in new_overrides.items():
            old_val = merged_overrides.get(k, before["assumptions"].get(k, "default"))
            self.change_log.append({
                "who": who,
                "what": k,
                "old_value": old_val,
                "new_value": new_val,
                "time": now_iso,
            })
            merged_overrides[k] = new_val

        merged_params["overrides"] = merged_overrides
        after = self.run(params=merged_params)

        before_ranks = {s["scenario_id"]: s["rank"] for s in before["scenario_ranking"]["ranked_scenarios"]}
        after_ranks = {s["scenario_id"]: s["rank"] for s in after["scenario_ranking"]["ranked_scenarios"]}
        rank_changes = []
        for s in after["scenario_ranking"]["ranked_scenarios"]:
            sid = s["scenario_id"]
            b_rank = before_ranks.get(sid)
            a_rank = after_ranks.get(sid)
            rank_changes.append({
                "scenario": s["scenario"],
                "before_rank": b_rank,
                "after_rank": a_rank,
                "delta": (b_rank - a_rank) if (b_rank and a_rank) else 0,
                "after_score": s["total_score"],
            })

        return {
            "before_totals": before["totals"],
            "after_totals": after["totals"],
            "before_preferred": before["scenario_ranking"]["preferred_option"],
            "after_preferred": after["scenario_ranking"]["preferred_option"],
            "rank_changes": rank_changes,
            "after_full": after,
            "change_log": list(self.change_log),
        }

    def explain(self, results: dict[str, Any]) -> str:
        """Step 5: Plain-language narrative grounded strictly in tool results."""
        t = results["totals"]
        sr = results["scenario_ranking"]
        gaps = [e["estate_name"] for e in results["estate_assessments"] if e["unmet_gap_MLD"] > 0.1]
        gap_str = ", ".join(gaps) if gaps else "None (100% of projected demand met)"
        return (
            f"{results['banner']}\n\n"
            f"For {results['year']} ({results['scenario']}), total water demand across the selected estates is "
            f"{t['total_demand_MLD']} MLD, with {t['total_supplied_MLD']} MLD met by the prioritized source mix "
            f"(unmet gap: {t['total_unmet_gap_MLD']} MLD; estates with gaps: {gap_str}).\n"
            f"Estimated capital investment (CAPEX) is ₹{t['total_capex_Cr']} Cr and annual operating cost (OPEX) "
            f"is ₹{t['total_opex_Cr_yr']} Cr/yr, against projected annual revenue of ₹{t['total_revenue_Cr_yr']} Cr/yr "
            f"(cost recovery ratio: {t['overall_cost_recovery_ratio']}x).\n"
            f"Preferred scenario: {sr['preferred_reason']}"
        )

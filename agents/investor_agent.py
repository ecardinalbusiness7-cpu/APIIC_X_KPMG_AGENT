"""
Investor Facilitation Agent (Cross-Agent Interoperability Demo).
Calls Land Bank data (land_bank.csv) and Water Source Agent live to verify
whether an investor's land (acres) and water (MLD) requirements can be supported.
Respects simple role-based access control (officer / senior_management / admin).
"""

from pathlib import Path
from typing import Any
import pandas as pd

from agents.base_agent import BaseAgent
from agents.water_source_agent import WaterSourceAgent, CORE_ESTATES
from models.config_loader import DATA_DIR

ROLE_PERMISSIONS = {
    "officer": {"can_view_land": True, "can_view_water": True, "can_view_financials": False},
    "senior_management": {"can_view_land": True, "can_view_water": True, "can_view_financials": True},
    "admin": {"can_view_land": True, "can_view_water": True, "can_view_financials": True},
}


class InvestorFacilitationAgent(BaseAgent):
    agent_id = "investor_agent"
    name = "Investor Facilitation Agent"
    pillars = ["Business Development", "Operational Efficiency"]

    def __init__(self, data_dir: Path | None = None):
        self.data_dir = data_dir or DATA_DIR
        self.water_agent = WaterSourceAgent(data_dir=self.data_dir)

    def validate(self, data: dict[str, Any] | None = None) -> dict[str, Any]:
        land_df = pd.read_csv(self.data_dir / "land_bank.csv")
        return {
            "data_status": "MOCK/ILLUSTRATIVE",
            "total_issues": 0 if not land_df.empty else 1,
            "issues": [] if not land_df.empty else [{"issue": "land_bank.csv is empty", "severity": "HIGH"}],
        }

    def select_models(self, request: dict[str, Any] | None = None) -> list[str]:
        return ["M2_SOURCE_AVAILABILITY", "M8_SOURCE_PRIORITIZATION", "M5_INFRA_CAPEX"]

    def run(self, chain: list[str] | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        p = params or {}
        required_water_mld = float(p.get("required_water_MLD", 8.0))
        required_land_acres = float(p.get("required_land_acres", 50.0))
        year = int(p.get("year", 2027))
        scenario = str(p.get("scenario", "BAU"))
        role = str(p.get("role", "senior_management")).lower()
        perms = ROLE_PERMISSIONS.get(role, ROLE_PERMISSIONS["officer"])

        land_df = pd.read_csv(self.data_dir / "land_bank.csv")
        estates_df = pd.read_csv(self.data_dir / "estates.csv")
        demand_df = pd.read_csv(self.data_dir / "demand.csv")
        est_names = dict(zip(estates_df["estate_id"], estates_df["name"]))
        est_districts = dict(zip(estates_df["estate_id"], estates_df["district"]))

        # Baseline water run
        base_water = self.water_agent.run(params={"year": year, "scenario": scenario, "estate_ids": CORE_ESTATES})
        base_by_estate = {e["estate_id"]: e for e in base_water["estate_assessments"]}

        matches = []
        for _, lr in land_df.iterrows():
            eid = str(lr["estate_id"])
            if eid not in CORE_ESTATES:
                continue
            avail_acres = float(lr["available_acres"])
            max_plot = float(lr["largest_contiguous_plot_acres"])
            land_ok = avail_acres >= required_land_acres and max_plot >= required_land_acres

            # Cross-agent live call: add investor's water demand to this estate and rerun WaterSourceAgent
            base_dem_row = demand_df[
                (demand_df["estate_id"] == eid) & (demand_df["year"] == year) & (demand_df["scenario"] == scenario)
            ]
            base_dem = float(base_dem_row.iloc[0]["demand_MLD"]) if not base_dem_row.empty else 0.0
            new_dem = round(base_dem + required_water_mld, 2)

            test_water = self.water_agent.run(
                params={
                    "year": year,
                    "scenario": scenario,
                    "estate_ids": CORE_ESTATES,
                    "overrides": {"demand_overrides": {eid: new_dem}},
                }
            )
            test_est = next(e for e in test_water["estate_assessments"] if e["estate_id"] == eid)
            base_est = base_by_estate[eid]

            water_ok = test_est["unmet_gap_MLD"] <= 0.1
            incremental_capex = round(test_est["capex_Cr"] - base_est["capex_Cr"], 1)
            incremental_opex = round(test_est["opex_Cr_yr"] - base_est["opex_Cr_yr"], 1)

            suitability = "SUITABLE" if (land_ok and water_ok) else ("PARTIAL (Gap)" if land_ok else "UNSUITABLE (Land)")

            item = {
                "estate_id": eid,
                "estate_name": est_names.get(eid, eid),
                "district": est_districts.get(eid, ""),
                "available_acres": avail_acres,
                "largest_contiguous_plot_acres": max_plot,
                "land_ok": land_ok,
                "base_demand_MLD": base_dem,
                "new_demand_MLD": new_dem,
                "water_unmet_gap_MLD": test_est["unmet_gap_MLD"],
                "water_ok": water_ok,
                "suitability": suitability,
            }
            if perms["can_view_financials"]:
                item["incremental_capex_Cr"] = incremental_capex
                item["incremental_opex_Cr_yr"] = incremental_opex
            else:
                item["incremental_capex_Cr"] = "Restricted (requires senior_management/admin)"
                item["incremental_opex_Cr_yr"] = "Restricted (requires senior_management/admin)"

            matches.append(item)

        matches.sort(key=lambda m: (not (m["land_ok"] and m["water_ok"]), m["water_unmet_gap_MLD"], -m["available_acres"]))

        return {
            "banner": "Decision-support output only. Data shown is MOCK/ILLUSTRATIVE.",
            "agent_id": self.agent_id,
            "role": role,
            "permissions": perms,
            "request": {
                "required_water_MLD": required_water_mld,
                "required_land_acres": required_land_acres,
                "year": year,
                "scenario": scenario,
            },
            "matches": matches,
            "recommended_estates": [m["estate_name"] for m in matches if m["suitability"] == "SUITABLE"],
        }

    def explain(self, results: dict[str, Any]) -> str:
        req = results["request"]
        recs = results["recommended_estates"]
        rec_str = ", ".join(recs) if recs else "None without infrastructure augmentation"
        return (
            f"For an investor requiring {req['required_water_MLD']} MLD water and {req['required_land_acres']} acres "
            f"in {req['year']} ({req['scenario']}), cross-agent checks (Land Bank + Water Source Agent) "
            f"identify the following fully suitable estates: {rec_str}."
        )

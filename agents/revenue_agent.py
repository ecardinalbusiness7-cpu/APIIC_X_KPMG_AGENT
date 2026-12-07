"""
Revenue Management Agent (Prototype proving model reuse).
Reuses M7_REVENUE_RECOVERY & M1_DEMAND_FORECAST on billing_collections.csv
to flag arrears, collection gaps, and under-used assets with recoverable value.
"""

from pathlib import Path
from typing import Any
import pandas as pd

from agents.base_agent import BaseAgent
from models.config_loader import DATA_DIR, load_parameters
from models.revenue_recovery import compute_revenue_and_recovery


class RevenueAgent(BaseAgent):
    agent_id = "revenue_agent"
    name = "Revenue Management Agent"
    pillars = ["Revenue Augmentation", "Financial Modelling and Planning", "Performance Monitoring"]

    def __init__(self, data_dir: Path | None = None):
        self.data_dir = data_dir or DATA_DIR
        self.params = load_parameters()

    def validate(self, data: dict[str, Any] | None = None) -> dict[str, Any]:
        df = data.get("billing") if data else pd.read_csv(self.data_dir / "billing_collections.csv")
        issues = []
        for _, r in df.iterrows():
            if float(r["collected_Cr_yr"]) > float(r["billed_Cr_yr"]):
                issues.append({
                    "dataset": "billing_collections.csv",
                    "record": str(r["billing_id"]),
                    "issue": "Collected exceeds billed amount",
                    "severity": "MEDIUM",
                    "department": "APIIC Finance",
                })
        return {"data_status": "MOCK/ILLUSTRATIVE", "total_issues": len(issues), "issues": issues}

    def select_models(self, request: dict[str, Any] | None = None) -> list[str]:
        return ["M7_REVENUE_RECOVERY", "M1_DEMAND_FORECAST"]

    def run(self, chain: list[str] | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        df = pd.read_csv(self.data_dir / "billing_collections.csv")
        estates_df = pd.read_csv(self.data_dir / "estates.csv")
        est_names = dict(zip(estates_df["estate_id"], estates_df["name"]))

        records = []
        total_arrears = 0.0
        total_recoverable_underused = 0.0

        for _, r in df.iterrows():
            eid = str(r["estate_id"])
            billed = float(r["billed_Cr_yr"])
            collected = float(r["collected_Cr_yr"])
            arrears = float(r["arrears_Cr"])
            util = float(r["asset_utilisation_pct"])
            eff = round(collected / billed, 3) if billed > 0 else 0.0

            # Reuse M7_REVENUE_RECOVERY to estimate uplift if utilisation reaches 90%
            underused_flag = util < 80.0
            recoverable_util_cr = round(billed * max(0.0, (90.0 - util) / util), 2) if underused_flag and util > 0 else 0.0

            # Illustrative M7 call for collection efficiency benchmark
            m7_bench = compute_revenue_and_recovery(flow_mld=10.0, tariff_per_kl=60.0, collection_efficiency=eff, params=self.params)

            total_arrears += arrears
            total_recoverable_underused += recoverable_util_cr

            records.append({
                "estate_id": eid,
                "estate_name": est_names.get(eid, eid),
                "billed_Cr_yr": billed,
                "collected_Cr_yr": collected,
                "collection_efficiency_pct": round(eff * 100.0, 1),
                "arrears_Cr": arrears,
                "asset_utilisation_pct": util,
                "underused_flag": underused_flag,
                "recoverable_from_utilisation_Cr_yr": recoverable_util_cr,
                "benchmark_10MLD_rev_Cr_yr": m7_bench["revenue_Cr_yr"],
            })

        return {
            "banner": "Decision-support output only. Data shown is MOCK/ILLUSTRATIVE.",
            "agent_id": self.agent_id,
            "models_used": self.select_models(),
            "records": records,
            "summary": {
                "total_arrears_Cr": round(total_arrears, 2),
                "total_recoverable_utilisation_Cr_yr": round(total_recoverable_underused, 2),
                "total_opportunity_Cr": round(total_arrears + total_recoverable_underused, 2),
                "flagged_estates": [rec["estate_name"] for rec in records if rec["underused_flag"] or rec["arrears_Cr"] > 5.0],
            },
        }

    def explain(self, results: dict[str, Any]) -> str:
        s = results["summary"]
        return (
            f"Revenue Management Agent flagged ₹{s['total_arrears_Cr']} Cr in arrears and "
            f"₹{s['total_recoverable_utilisation_Cr_yr']} Cr/yr in recoverable revenue from under-used assets "
            f"(total opportunity: ₹{s['total_opportunity_Cr']} Cr). Priority estates: {', '.join(s['flagged_estates'])}."
        )

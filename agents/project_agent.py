"""
Infrastructure Project Monitoring Agent (Prototype proving model reuse).
Reuses rules-based & cost variance models on project_progress.csv
to flag schedule delays and CAPEX cost overruns.
"""

from pathlib import Path
from typing import Any
import pandas as pd

from agents.base_agent import BaseAgent
from models.config_loader import DATA_DIR, load_parameters


class ProjectMonitoringAgent(BaseAgent):
    agent_id = "project_agent"
    name = "Infrastructure Project Monitoring Agent"
    pillars = ["Performance Monitoring", "Operational Efficiency", "Cost Optimization"]

    def __init__(self, data_dir: Path | None = None):
        self.data_dir = data_dir or DATA_DIR
        self.params = load_parameters()

    def validate(self, data: dict[str, Any] | None = None) -> dict[str, Any]:
        df = data.get("projects") if data else pd.read_csv(self.data_dir / "project_progress.csv")
        issues = []
        for _, r in df.iterrows():
            if float(r["planned_cost_Cr"]) <= 0:
                issues.append({
                    "dataset": "project_progress.csv",
                    "record": str(r["project_id"]),
                    "issue": "Planned cost must be > 0",
                    "severity": "HIGH",
                    "department": "APIIC PMU",
                })
        return {"data_status": "MOCK/ILLUSTRATIVE", "total_issues": len(issues), "issues": issues}

    def select_models(self, request: dict[str, Any] | None = None) -> list[str]:
        return ["M2_SOURCE_AVAILABILITY", "M5_INFRA_CAPEX"]

    def run(self, chain: list[str] | None = None, params: dict[str, Any] | None = None) -> dict[str, Any]:
        df = pd.read_csv(self.data_dir / "project_progress.csv")
        estates_df = pd.read_csv(self.data_dir / "estates.csv")
        est_names = dict(zip(estates_df["estate_id"], estates_df["name"]))

        projects = []
        delayed_count = 0
        total_overrun = 0.0

        for _, r in df.iterrows():
            planned_cost = float(r["planned_cost_Cr"])
            actual_cost = float(r["actual_cost_Cr"])
            cost_var_cr = round(actual_cost - planned_cost, 2)
            cost_var_pct = round((cost_var_cr / planned_cost) * 100.0, 1) if planned_cost > 0 else 0.0

            planned_m = int(r["planned_months"])
            proj_m = int(r["projected_months"])
            delay_m = proj_m - planned_m

            is_delayed = delay_m > 0 or str(r["status"]).lower() in {"delayed", "at risk"}
            if is_delayed:
                delayed_count += 1
            if cost_var_cr > 0:
                total_overrun += cost_var_cr

            projects.append({
                "project_id": str(r["project_id"]),
                "estate_id": str(r["estate_id"]),
                "estate_name": est_names.get(str(r["estate_id"]), str(r["estate_id"])),
                "project_name": str(r["project_name"]),
                "planned_cost_Cr": planned_cost,
                "actual_cost_Cr": actual_cost,
                "cost_variance_Cr": cost_var_cr,
                "cost_variance_pct": cost_var_pct,
                "planned_months": planned_m,
                "projected_months": proj_m,
                "delay_months": delay_m,
                "status": str(r["status"]),
                "risk_flag": "HIGH" if (delay_m >= 5 or cost_var_pct >= 15.0) else ("MEDIUM" if is_delayed else "LOW"),
            })

        return {
            "banner": "Decision-support output only. Data shown is MOCK/ILLUSTRATIVE.",
            "agent_id": self.agent_id,
            "models_used": self.select_models(),
            "projects": projects,
            "summary": {
                "total_projects": len(projects),
                "delayed_or_at_risk": delayed_count,
                "total_cost_overrun_Cr": round(total_overrun, 2),
            },
        }

    def explain(self, results: dict[str, Any]) -> str:
        s = results["summary"]
        return (
            f"Project Monitoring Agent reviewed {s['total_projects']} infrastructure works: "
            f"{s['delayed_or_at_risk']} project(s) are delayed or at risk, with a combined cost overrun of "
            f"₹{s['total_cost_overrun_Cr']} Cr."
        )

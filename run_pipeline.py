"""
CLI Fallback (No LLM required) for the APIIC Integrated Decision Support Framework.
Runs the full 6-step Water Source Agent pipeline, generates Excel/Markdown/PDF outputs,
and demonstrates What-If sensitivity and cross-agent interoperability.
"""

import argparse
from datetime import datetime
from agents.water_source_agent import WaterSourceAgent, CORE_ESTATES
from agents.revenue_agent import RevenueAgent
from agents.project_agent import ProjectMonitoringAgent
from agents.investor_agent import InvestorFacilitationAgent
from models.exporters import export_excel, export_markdown_summary, export_pdf_summary


def main():
    parser = argparse.ArgumentParser(description="APIIC Decision Support CLI (No-LLM Fallback)")
    parser.add_argument("--year", type=int, default=2027, choices=[2026, 2027, 2040])
    parser.add_argument("--scenario", type=str, default="BAU", choices=["BAU", "rapid_growth"])
    parser.add_argument("--reuse-tariff", type=float, default=None, help="Optional what-if reuse tariff (Rs/kL)")
    parser.add_argument("--investor-mld", type=float, default=8.0, help="Investor water requirement (MLD)")
    parser.add_argument("--investor-acres", type=float, default=50.0, help="Investor land requirement (acres)")
    args = parser.parse_args()

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    water_agent = WaterSourceAgent()

    print("=" * 72)
    print("APIIC INTEGRATED DECISION SUPPORT FRAMEWORK (CLI - DIRECT MODE)")
    print("Banner: Decision-support output only. Approval rests with authorised APIIC officials.")
    print("Data Status: MOCK/ILLUSTRATIVE")
    print("=" * 72)

    # Step 2: Data Quality Report
    dq = water_agent.validate()
    print(f"\n[Step 2] Data Quality Report: {dq['total_issues']} issues flagged ({dq['high_severity']} HIGH)")
    for iss in dq["issues"]:
        print(f"  - [{iss['severity']}] {iss['dataset']} ({iss['record']}): {iss['issue']} -> Confirm with {iss['department']}")

    # Step 4 & 5: Run Water Source Pipeline
    base_params = {"year": args.year, "scenario": args.scenario, "estate_ids": CORE_ESTATES}
    res = water_agent.run(params=base_params)
    t = res["totals"]
    print(f"\n[Step 4-5] Water Source Pipeline ({args.year} {args.scenario}):")
    print(f"  Demand: {t['total_demand_MLD']} MLD | Supplied: {t['total_supplied_MLD']} MLD | Gap: {t['total_unmet_gap_MLD']} MLD")
    print(f"  Total CAPEX: ₹{t['total_capex_Cr']} Cr | Total OPEX: ₹{t['total_opex_Cr_yr']} Cr/yr | Revenue: ₹{t['total_revenue_Cr_yr']} Cr/yr")
    print(f"  Preferred Scenario: {res['scenario_ranking']['preferred_reason']}")

    # Export Excel, Markdown, PDF
    xlsx_path = export_excel(res, run_id)
    md_path = export_markdown_summary(res, run_id)
    pdf_path = export_pdf_summary(res, run_id)
    print(f"\n[Outputs] Written:\n  - {xlsx_path}\n  - {md_path}\n  - {pdf_path}")

    # Step 6: Optional What-If
    if args.reuse_tariff is not None:
        wif = water_agent.what_if(base_params, {"reuse_tariff": args.reuse_tariff}, who="CLI Official")
        print(f"\n[Step 6] What-If (reuse_tariff = ₹{args.reuse_tariff}/kL):")
        print(f"  Revenue before: ₹{wif['before_totals']['total_revenue_Cr_yr']} Cr/yr -> after: ₹{wif['after_totals']['total_revenue_Cr_yr']} Cr/yr")
        print(f"  Preferred before: {wif['before_preferred']} -> after: {wif['after_preferred']}")

    # Section 8: Interoperability Demo
    rev_res = RevenueAgent().run()
    prj_res = ProjectMonitoringAgent().run()
    inv_res = InvestorFacilitationAgent().run(params={
        "required_water_MLD": args.investor_mld,
        "required_land_acres": args.investor_acres,
        "role": "senior_management",
    })
    print("\n[Interoperability Demo]")
    print(f"  - Revenue Agent: {RevenueAgent().explain(rev_res)}")
    print(f"  - Project Agent: {ProjectMonitoringAgent().explain(prj_res)}")
    print(f"  - Investor Agent: {InvestorFacilitationAgent().explain(inv_res)}")


if __name__ == "__main__":
    main()

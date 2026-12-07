"""
Report exporters for APIIC Decision Support Framework.
Every run writes:
1. An Excel workbook with 7 tabs: Data Quality, Source Assessment, CAPEX-OPEX, Revenue, Scenarios, Assumptions, Change Log.
2. A concise 2-page Markdown and PDF summary for APIIC officials.
"""

from pathlib import Path
from typing import Any
import pandas as pd
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from reportlab.lib import colors

from models.config_loader import OUTPUTS_DIR


def export_excel(results: dict[str, Any], run_id: str, output_dir: Path | None = None) -> Path:
    out = output_dir or OUTPUTS_DIR
    out.mkdir(parents=True, exist_ok=True)
    xlsx_path = out / f"apiic_water_report_{run_id}.xlsx"

    dq_df = pd.DataFrame(results["data_quality_report"]["issues"] or [{"note": "No issues"}])
    lines_df = pd.DataFrame(results["line_items"])

    src_cols = ["estate_id", "estate_name", "district", "demand_MLD", "source_id", "source_name", "source_type", "share_pct", "supplied_MLD", "distance_km", "distance_estimated", "existing_infra"]
    src_df = lines_df[[c for c in src_cols if c in lines_df.columns]] if not lines_df.empty else pd.DataFrame()

    cap_cols = ["estate_name", "source_name", "supplied_MLD", "distance_km", "distance_factor", "elevation_diff_m", "elevation_factor", "existing_infra", "capex_Cr", "capex_status", "opex_Cr_yr"]
    cap_df = lines_df[[c for c in cap_cols if c in lines_df.columns]] if not lines_df.empty else pd.DataFrame()

    rev_cols = ["estate_name", "source_name", "supplied_MLD", "tariff_Rs_per_kL", "revenue_Cr_yr", "opex_Cr_yr", "cost_recovery_ratio"]
    rev_df = lines_df[[c for c in rev_cols if c in lines_df.columns]] if not lines_df.empty else pd.DataFrame()

    scen_rows = []
    for s in results["scenario_ranking"]["ranked_scenarios"]:
        row = {
            "rank": s["rank"],
            "scenario": s["scenario"],
            "capex_Cr": s["capex_Cr"],
            "opex_Cr_yr": s["opex_Cr_yr"],
            "net_revenue_Cr_yr": s["net_revenue_Cr_yr"],
            "breakeven_yrs": s["breakeven_yrs"],
            "freshwater_use_MLD": s["freshwater_use_MLD"],
            "total_score": s["total_score"],
            "viable": s["viable"],
            "notes": s["notes"],
        }
        scen_rows.append(row)
    scen_df = pd.DataFrame(scen_rows)

    assump_rows = [{"parameter": k, "value": v} for k, v in results["assumptions"].items()]
    assump_rows.append({"parameter": "banner", "value": results["banner"]})
    assump_df = pd.DataFrame(assump_rows)

    changelog_df = pd.DataFrame(results.get("change_log") or [{"who": "-", "what": "Initial run", "old_value": "-", "new_value": "-", "time": "-"}])

    with pd.ExcelWriter(xlsx_path, engine="openpyxl") as writer:
        dq_df.to_excel(writer, sheet_name="Data Quality", index=False)
        src_df.to_excel(writer, sheet_name="Source Assessment", index=False)
        cap_df.to_excel(writer, sheet_name="CAPEX-OPEX", index=False)
        rev_df.to_excel(writer, sheet_name="Revenue", index=False)
        scen_df.to_excel(writer, sheet_name="Scenarios", index=False)
        assump_df.to_excel(writer, sheet_name="Assumptions", index=False)
        changelog_df.to_excel(writer, sheet_name="Change Log", index=False)

    return xlsx_path


def export_markdown_summary(results: dict[str, Any], run_id: str, output_dir: Path | None = None) -> Path:
    out = output_dir or OUTPUTS_DIR
    out.mkdir(parents=True, exist_ok=True)
    md_path = out / f"apiic_water_summary_{run_id}.md"

    t = results["totals"]
    sr = results["scenario_ranking"]
    dq = results["data_quality_report"]

    lines = [
        f"# APIIC Water Source & Infrastructure Planning Summary ({results['year']} {results['scenario']})",
        "",
        f"> **{results['banner']}**",
        "",
        "## 1. Executive Totals",
        f"- **Total Demand:** {t['total_demand_MLD']} MLD | **Supplied:** {t['total_supplied_MLD']} MLD | **Unmet Gap:** {t['total_unmet_gap_MLD']} MLD",
        f"- **Estimated CAPEX:** ₹{t['total_capex_Cr']} Cr | **Annual OPEX:** ₹{t['total_opex_Cr_yr']} Cr/yr",
        f"- **Projected Revenue:** ₹{t['total_revenue_Cr_yr']} Cr/yr | **Cost Recovery Ratio:** {t['overall_cost_recovery_ratio']}x",
        f"- **Preferred Scenario:** {sr['preferred_reason']}",
        "",
        "## 2. Data Quality Report",
        f"Total flagged items: **{dq['total_issues']}** (High severity: {dq['high_severity']})",
        "",
        "| Dataset | Record | Severity | Issue | Confirm With |",
        "|---|---|---|---|---|",
    ]
    for iss in dq["issues"]:
        lines.append(f"| {iss['dataset']} | {iss['record']} | {iss['severity']} | {iss['issue']} | {iss['department']} |")

    lines.extend([
        "",
        "## 3. Estate-wise Summary",
        "| Estate | District | Demand (MLD) | Supplied (MLD) | Gap (MLD) | CAPEX (₹ Cr) | OPEX (₹ Cr/yr) | Revenue (₹ Cr/yr) |",
        "|---|---|---|---|---|---|---|---|",
    ])
    for e in results["estate_assessments"]:
        lines.append(
            f"| {e['estate_name']} | {e['district']} | {e['demand_MLD']} | {e['total_supplied_MLD']} | "
            f"{e['unmet_gap_MLD']} | {e['capex_Cr']} | {e['opex_Cr_yr']} | {e['revenue_Cr_yr']} |"
        )

    lines.extend([
        "",
        "## 4. Scenario Ranking",
        "| Rank | Scenario | CAPEX (₹ Cr) | OPEX (₹ Cr/yr) | Net Rev (₹ Cr/yr) | Break-even | Score |",
        "|---|---|---|---|---|---|---|",
    ])
    for s in sr["ranked_scenarios"]:
        lines.append(
            f"| {s['rank']} | {s['scenario']} | {s['capex_Cr']} | {s['opex_Cr_yr']} | "
            f"{s['net_revenue_Cr_yr']} | {s['breakeven_yrs']} | {s['total_score']} |"
        )

    md_path.write_text("\n".join(lines), encoding="utf-8")
    return md_path


def export_pdf_summary(results: dict[str, Any], run_id: str, output_dir: Path | None = None) -> Path:
    out = output_dir or OUTPUTS_DIR
    out.mkdir(parents=True, exist_ok=True)
    pdf_path = out / f"apiic_water_summary_{run_id}.pdf"

    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(pdf_path), pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    story = []

    t = results["totals"]
    sr = results["scenario_ranking"]

    story.append(Paragraph(f"APIIC Water Source & Infrastructure Summary ({results['year']} {results['scenario']})", styles["Title"]))
    story.append(Paragraph(results["banner"], styles["Italic"]))
    story.append(Spacer(1, 10))

    story.append(Paragraph("1. Executive Totals", styles["Heading2"]))
    story.append(Paragraph(
        f"Demand: {t['total_demand_MLD']} MLD | Supplied: {t['total_supplied_MLD']} MLD | Gap: {t['total_unmet_gap_MLD']} MLD<br/>"
        f"CAPEX: Rs {t['total_capex_Cr']} Cr | OPEX: Rs {t['total_opex_Cr_yr']} Cr/yr | Revenue: Rs {t['total_revenue_Cr_yr']} Cr/yr<br/>"
        f"Preferred Scenario: {sr['preferred_reason']}",
        styles["BodyText"],
    ))
    story.append(Spacer(1, 10))

    story.append(Paragraph("2. Estate-wise Assessment", styles["Heading2"]))
    est_table_data = [["Estate", "Demand (MLD)", "Supplied", "Gap", "CAPEX (Cr)", "OPEX (Cr/yr)", "Rev (Cr/yr)"]]
    for e in results["estate_assessments"]:
        est_table_data.append([
            e["estate_name"], e["demand_MLD"], e["total_supplied_MLD"],
            e["unmet_gap_MLD"], e["capex_Cr"], e["opex_Cr_yr"], e["revenue_Cr_yr"],
        ])
    tbl = Table(est_table_data, repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 10))

    story.append(Paragraph("3. Scenario Comparison & Ranking", styles["Heading2"]))
    scen_data = [["Rank", "Scenario", "CAPEX", "OPEX/yr", "Net Rev/yr", "Break-even", "Score"]]
    for s in sr["ranked_scenarios"]:
        scen_data.append([
            s["rank"], s["scenario"][:38], s["capex_Cr"], s["opex_Cr_yr"],
            s["net_revenue_Cr_yr"], s["breakeven_yrs"], s["total_score"],
        ])
    stbl = Table(scen_data, repeatRows=1)
    stbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e3a5f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
    ]))
    story.append(stbl)

    doc.build(story)
    return pdf_path

"""
Seeded, reproducible mock data generator for the APIIC Integrated Decision Support Framework.
All generated datasets are clearly labeled MOCK/ILLUSTRATIVE.
Includes 4 deliberate data quality errors so the validation step can demonstrate catching them.
"""

import math
from pathlib import Path
import pandas as pd

DATA_DIR = Path(__file__).resolve().parent
DATA_STATUS = "MOCK"


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2 * r * math.asin(math.sqrt(a)), 2)


def generate_all(output_dir: Path = DATA_DIR) -> dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    written: dict[str, Path] = {}

    # 1. estates.csv (5 core estates + 6 filler estates for scale tests; 1 deliberate missing lon)
    estates_rows = [
        ("EST_SRICITY", "Sri City", "Tirupati", 13.5535, 79.9985, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_ORVAKAL", "Orvakal", "Kurnool", 15.6918, 78.1528, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_KOPPARTHY", "Kopparthy", "YSR Kadapa", 14.4820, 78.7380, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_NAIDUPETA", "Naidupeta", "Tirupati", 13.9030, 79.8960, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_HINDUPUR", "Hindupur", "Sri Sathya Sai", 13.8280, 77.4910, "", "APIIC GIS (Mock)", DATA_STATUS),
        # Extra filler estates for scale testing
        ("EST_ATCHUTAPURAM", "Atchutapuram SEZ", "Anakapalli", 17.5620, 82.9780, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_MENAKUR", "Menakur", "Tirupati", 13.9600, 79.8200, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_PYDIBHIMAVARAM", "Pydibhimavaram", "Srikakulam", 18.1320, 83.6210, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_DONAKONDA", "Donakonda", "Prakasam", 15.8380, None, "", "APIIC GIS (Mock)", DATA_STATUS),  # Deliberate Error #1: missing lon
        ("EST_MALLAVALLI", "Mallavalli", "Krishna", 16.6950, 80.9380, "", "APIIC GIS (Mock)", DATA_STATUS),
        ("EST_KAKINADA", "Kakinada SEZ", "Kakinada", 17.0750, 82.2950, "", "APIIC GIS (Mock)", DATA_STATUS),
    ]
    df_estates = pd.DataFrame(
        estates_rows,
        columns=["estate_id", "name", "district", "lat", "lon", "boundary", "source", "data_status"],
    )
    p = output_dir / "estates.csv"
    df_estates.to_csv(p, index=False)
    written["estates"] = p

    # 2. demand.csv (2026, 2027, 2040 x BAU, rapid_growth; 1 deliberate negative demand)
    base_2027_bau = {
        "EST_SRICITY": 44.0,
        "EST_ORVAKAL": 42.0,
        "EST_KOPPARTHY": 46.0,
        "EST_NAIDUPETA": 21.0,
        "EST_HINDUPUR": 15.0,
        "EST_ATCHUTAPURAM": 38.0,
        "EST_MENAKUR": 14.0,
        "EST_PYDIBHIMAVARAM": 18.0,
        "EST_DONAKONDA": 12.0,
        "EST_MALLAVALLI": 16.0,
        "EST_KAKINADA": 32.0,
    }
    demand_rows = []
    for eid, d27 in base_2027_bau.items():
        # 2026
        demand_rows.append((eid, 2026, "BAU", round(d27 * 0.92, 2), "APIIC Engineering Dept (Mock)", DATA_STATUS))
        if eid == "EST_DONAKONDA":
            # Deliberate Error #2: negative demand
            demand_rows.append((eid, 2026, "rapid_growth", -5.0, "APIIC Engineering Dept (Mock)", DATA_STATUS))
        else:
            demand_rows.append((eid, 2026, "rapid_growth", round(d27 * 1.15, 2), "APIIC Engineering Dept (Mock)", DATA_STATUS))
        # 2027
        demand_rows.append((eid, 2027, "BAU", d27, "APIIC Engineering Dept (Mock)", DATA_STATUS))
        demand_rows.append((eid, 2027, "rapid_growth", round(d27 * 1.30, 2), "APIIC Engineering Dept (Mock)", DATA_STATUS))
        # 2040
        demand_rows.append((eid, 2040, "BAU", round(d27 * 1.90, 2), "APIIC Engineering Dept (Mock)", DATA_STATUS))
        demand_rows.append((eid, 2040, "rapid_growth", round(d27 * 2.40, 2), "APIIC Engineering Dept (Mock)", DATA_STATUS))

    df_demand = pd.DataFrame(
        demand_rows,
        columns=["estate_id", "year", "scenario", "demand_MLD", "source", "data_status"],
    )
    p = output_dir / "demand.csv"
    df_demand.to_csv(p, index=False)
    written["demand"] = p

    # 3. sources.csv (reservoirs, STPs, seawater, municipal; 1 deliberate zero-quantity source)
    sources_rows = [
        ("SRC_KANDALERU", "Kandaleru Reservoir", "reservoir", 14.3350, 79.6220, 36.6, 63.4, 1, "Water Resources Dept (Mock)", DATA_STATUS),
        ("SRC_SRISAILAM", "Srisailam Reservoir and Orvakal supply", "reservoir", 16.0870, 78.8970, 32.1, 45.0, 1, "Water Resources Dept (Mock)", DATA_STATUS),
        ("SRC_SPVB", "SPVB Reservoir", "reservoir", 14.7250, 78.3950, 26.0, 30.0, 1, "Water Resources Dept (Mock)", DATA_STATUS),
        ("SRC_SOMASILA", "Somasila Reservoir", "reservoir", 14.4910, 79.3080, 25.0, 40.0, 1, "Water Resources Dept (Mock)", DATA_STATUS),
        ("SRC_GOLLAPALLI", "Gollapalli Reservoir", "reservoir", 14.1280, 77.6120, 20.0, 15.0, 1, "Water Resources Dept (Mock)", DATA_STATUS),
        ("SRC_YELERU", "Yeleru Canal", "canal", 17.3020, 82.0620, 45.0, 30.0, 1, "Water Resources Dept (Mock)", DATA_STATUS),
        ("SRC_SEAWATER_KAKINADA", "Bay of Bengal Desalination (Coastal)", "seawater", 17.0500, 82.3200, 50.0, 0.0, 2, "APSAC Coastal Survey (Mock)", DATA_STATUS),
        ("SRC_TIRUPATI_STP", "Tirupati STP", "STP", 13.6288, 79.4192, 25.0, 5.0, 3, "Municipal Authority (Mock)", DATA_STATUS),
        ("SRC_KURNOOL_STP", "Kurnool STP", "STP", 15.8281, 78.0373, 15.0, 3.0, 3, "Municipal Authority (Mock)", DATA_STATUS),
        ("SRC_KADAPA_STP", "Kadapa STP", "STP", 14.4673, 78.8242, 25.0, 4.0, 3, "Municipal Authority (Mock)", DATA_STATUS),
        ("SRC_NELLORE_STP", "Nellore STP", "STP", 14.4426, 79.9865, 15.0, 2.0, 3, "Municipal Authority (Mock)", DATA_STATUS),
        ("SRC_VIZAG_STP", "Visakhapatnam STP", "STP", 17.6868, 83.2185, 30.0, 5.0, 3, "Municipal Authority (Mock)", DATA_STATUS),
        # Deliberate Error #3: source available quantity of zero
        ("SRC_TANKER_TEMP", "Emergency Municipal Tanker Supply", "municipal", 15.5000, 79.5000, 0.0, 0.0, 4, "Municipal Authority (Mock)", DATA_STATUS),
    ]
    df_sources = pd.DataFrame(
        sources_rows,
        columns=["source_id", "name", "type", "lat", "lon", "available_MLD", "existing_allocation_MLD", "priority", "source", "data_status"],
    )
    p = output_dir / "sources.csv"
    df_sources.to_csv(p, index=False)
    written["sources"] = p

    # 4. routes.csv (exact reference routes + plausible mock values for other pairs)
    # Seeded reference routes with base_opex_cr_per_mld within [0.70, 0.80]
    exact_routes = {
        ("SRC_KANDALERU", "EST_SRICITY"): (152.6, -150.9, "Y", 24.0, 0.80),
        ("SRC_TIRUPATI_STP", "EST_SRICITY"): (93.2, -25.0, "N", 0.0, 0.70),
        ("SRC_SRISAILAM", "EST_ORVAKAL"): (53.1, 45.0, "Y", 32.1, 0.80),
        ("SRC_KURNOOL_STP", "EST_ORVAKAL"): (26.0, 120.0, "N", 0.0, 0.70),
        ("SRC_SPVB", "EST_KOPPARTHY"): (57.0, 342.0, "Y", 26.0, 0.80),
        ("SRC_KADAPA_STP", "EST_KOPPARTHY"): (14.0, 35.0, "N", 0.0, 0.70),
        ("SRC_KANDALERU", "EST_NAIDUPETA"): (93.6, 20.0, "Y", 12.6, 0.70),
        ("SRC_NELLORE_STP", "EST_NAIDUPETA"): (64.2, 18.0, "N", 0.0, 0.70),
        ("SRC_GOLLAPALLI", "EST_HINDUPUR"): (46.7, 140.0, "Y", 15.0, 0.70),
        # Filler estate primary routes
        ("SRC_YELERU", "EST_ATCHUTAPURAM"): (42.0, -30.0, "Y", 30.0, 0.75),
        ("SRC_VIZAG_STP", "EST_ATCHUTAPURAM"): (28.0, 15.0, "N", 0.0, 0.70),
        ("SRC_SOMASILA", "EST_MENAKUR"): (74.0, 25.0, "N", 0.0, 0.75),
        ("SRC_YELERU", "EST_KAKINADA"): (35.0, -10.0, "Y", 20.0, 0.75),
        ("SRC_SEAWATER_KAKINADA", "EST_KAKINADA"): (12.0, 15.0, "N", 0.0, 0.80),
    }

    estate_coords = {r[0]: (r[3], r[4]) for r in estates_rows}
    source_coords = {r[0]: (r[3], r[4]) for r in sources_rows}

    core_set = {"EST_SRICITY", "EST_ORVAKAL", "EST_KOPPARTHY", "EST_NAIDUPETA", "EST_HINDUPUR"}
    route_rows = []
    for sid, (slat, slon) in source_coords.items():
        for eid, (elat, elon) in estate_coords.items():
            if (sid, eid) in exact_routes:
                dist, elev, ex_inf, ex_cap, bopex = exact_routes[(sid, eid)]
                route_rows.append((sid, eid, dist, elev, ex_inf, ex_cap, bopex, "APIIC Engineering / GIS (Mock)", DATA_STATUS))
            elif eid not in core_set:
                # Plausible mock routes for filler estates (scale tests)
                if elat is None or elon is None:
                    dist = None  # missing distance due to missing coord
                elif sid == "SRC_VIZAG_STP" and eid == "EST_PYDIBHIMAVARAM":
                    dist = None  # test haversine fallback
                else:
                    hv = haversine_km(slat, slon, elat, elon)
                    if hv > 180.0:
                        continue  # outside feasible basin corridor
                    dist = round(hv * 1.18, 1)
                elev = 35.0
                ex_inf = "N"
                ex_cap = 0.0
                bopex = 0.75
                route_rows.append((sid, eid, dist, elev, ex_inf, ex_cap, bopex, "APIIC Engineering / GIS (Mock)", DATA_STATUS))

    df_routes = pd.DataFrame(
        route_rows,
        columns=[
            "source_id",
            "estate_id",
            "distance_km",
            "elevation_diff_m",
            "existing_infra",
            "existing_capacity_MLD",
            "base_opex_cr_per_mld",
            "source",
            "data_status",
        ],
    )
    p = output_dir / "routes.csv"
    df_routes.to_csv(p, index=False)
    written["routes"] = p

    # 5. groundwater_quality.csv
    gw_rows = [
        ("GW_SRICITY_1", "EST_SRICITY", "Y", 480, "APSAC (Mock)", DATA_STATUS),
        ("GW_ORVAKAL_1", "EST_ORVAKAL", "N", 1420, "APSAC (Mock)", DATA_STATUS),
        ("GW_KOPPARTHY_1", "EST_KOPPARTHY", "N", 1680, "APSAC (Mock)", DATA_STATUS),
        ("GW_NAIDUPETA_1", "EST_NAIDUPETA", "Y", 520, "APSAC (Mock)", DATA_STATUS),
        ("GW_HINDUPUR_1", "EST_HINDUPUR", "N", 1310, "APSAC (Mock)", DATA_STATUS),
        ("GW_ATCHUTAPURAM_1", "EST_ATCHUTAPURAM", "N", 1850, "APSAC (Mock)", DATA_STATUS),
    ]
    df_gw = pd.DataFrame(gw_rows, columns=["zone_id", "estate_id", "potable", "TDS_mg_L", "source", "data_status"])
    p = output_dir / "groundwater_quality.csv"
    df_gw.to_csv(p, index=False)
    written["groundwater_quality"] = p

    # 6. cost_benchmarks.csv
    cb_rows = [
        ("pipeline_cost", 2.0, "Cr_per_km", "Schedule of Rates 2025-26 (Mock)", DATA_STATUS),
        ("infrastructure_uplift", 1.40, "multiplier", "Schedule of Rates 2025-26 (Mock)", DATA_STATUS),
        ("base_opex_min", 0.70, "Cr_per_MLD_yr", "Schedule of Rates 2025-26 (Mock)", DATA_STATUS),
        ("base_opex_max", 0.80, "Cr_per_MLD_yr", "Schedule of Rates 2025-26 (Mock)", DATA_STATUS),
    ]
    df_cb = pd.DataFrame(cb_rows, columns=["item", "value", "unit", "source", "data_status"])
    p = output_dir / "cost_benchmarks.csv"
    df_cb.to_csv(p, index=False)
    written["cost_benchmarks"] = p

    # 7. tariffs.csv (fresh 60, reuse 96, collection_efficiency 0.80 + 1 deliberate error: 600 Rs/kL)
    tariff_rows = [
        ("fresh", 60.0, 0.80, "APIIC Tariff Schedule (Mock)", DATA_STATUS),
        ("reuse", 96.0, 0.80, "APIIC Tariff Schedule (Mock)", DATA_STATUS),
        # Deliberate Error #4: tariff typed as 600 (outside plausible range 5-250)
        ("emergency_typo", 600.0, 0.80, "APIIC Tariff Schedule (Mock)", DATA_STATUS),
    ]
    df_tariffs = pd.DataFrame(
        tariff_rows,
        columns=["water_type", "tariff_Rs_per_kL", "collection_efficiency", "source", "data_status"],
    )
    p = output_dir / "tariffs.csv"
    df_tariffs.to_csv(p, index=False)
    written["tariffs"] = p

    # 8. priority_rules.csv
    prio_rows = [
        (1, "reservoir", "APIIC Water Policy (Mock)", DATA_STATUS),
        (1, "canal", "APIIC Water Policy (Mock)", DATA_STATUS),
        (2, "seawater", "APIIC Water Policy (Mock)", DATA_STATUS),
        (3, "STP", "APIIC Water Policy (Mock)", DATA_STATUS),
        (4, "municipal", "APIIC Water Policy (Mock)", DATA_STATUS),
    ]
    df_prio = pd.DataFrame(prio_rows, columns=["rank", "source_type", "source", "data_status"])
    p = output_dir / "priority_rules.csv"
    df_prio.to_csv(p, index=False)
    written["priority_rules"] = p

    # 9. alternative_scenarios.csv (5 options in Section 5 + 2 desalination options)
    scen_rows = [
        (
            "SCN_CURRENT",
            "Current arrangement (100% reservoir water)",
            0.0,
            82.0,
            213.0,
            "n.a.",
            168.0,
            0.65,
            0.90,
            0.50,
            "Baseline: existing reservoir infrastructure only; high freshwater dependence",
            "APIIC Illustrative Note (Mock)",
            DATA_STATUS,
        ),
        (
            "SCN_STP_REUSE",
            "Municipal STP reuse",
            553.0,
            149.0,
            226.0,
            "8-10 yrs",
            110.0,
            0.85,
            0.85,
            0.85,
            "Gain +₹13 Cr/yr over baseline; combines primary reservoirs with municipal STPs",
            "APIIC Illustrative Note (Mock)",
            DATA_STATUS,
        ),
        (
            "SCN_DECENT_CETP",
            "Decentralised CETP at each estate",
            758.0,
            206.0,
            222.0,
            "7-9 yrs",
            120.0,
            0.80,
            0.70,
            0.80,
            "Gain +₹9-10 Cr/yr over baseline; higher OPEX across 5 separate plants",
            "APIIC Illustrative Note (Mock)",
            DATA_STATUS,
        ),
        (
            "SCN_DECENT_CETP_STP",
            "Decentralised CETP with STP reuse",
            1311.0,
            208.0,
            229.0,
            "7-9 yrs",
            84.3,
            0.92,
            0.65,
            0.95,
            "Gain +₹16 Cr/yr over baseline; freshwater use falls to 84.3 MLD",
            "APIIC Illustrative Note (Mock)",
            DATA_STATUS,
        ),
        (
            "SCN_CENT_CETP_STP",
            "Centralised CETP with STP reuse (Sri City, Naidupeta only)",
            815.0,
            69.0,
            98.0,
            "8-9 yrs",
            52.0,
            0.82,
            0.75,
            0.82,
            "Net revenue ₹93-103 Cr/yr (mid ₹98 Cr/yr); gain +₹5-15 Cr/yr for coastal cluster",
            "APIIC Illustrative Note (Mock)",
            DATA_STATUS,
        ),
        (
            "SCN_DESAL_50",
            "Desalination 50 MLD (coastal cluster)",
            799.0,
            165.0,
            180.0,
            "9-10 yrs",
            0.0,
            0.95,
            0.72,
            0.88,
            "Viable for larger coastal clusters (e.g., Sri City / Naidupeta / Kakinada)",
            "APIIC Illustrative Note (Mock)",
            DATA_STATUS,
        ),
        (
            "SCN_DESAL_15",
            "Desalination 15 MLD (standalone)",
            285.0,
            72.0,
            35.0,
            "unviable",
            0.0,
            0.70,
            0.60,
            0.70,
            "Financially unviable under assumed tariff and scale conditions",
            "APIIC Illustrative Note (Mock)",
            DATA_STATUS,
        ),
    ]
    df_scen = pd.DataFrame(
        scen_rows,
        columns=[
            "scenario_id",
            "scenario",
            "capex_Cr",
            "opex_Cr_yr",
            "net_revenue_Cr_yr",
            "breakeven_yrs",
            "freshwater_use_MLD",
            "reliability_score",
            "feasibility_score",
            "sustainability_score",
            "notes",
            "source",
            "data_status",
        ],
    )
    p = output_dir / "alternative_scenarios.csv"
    df_scen.to_csv(p, index=False)
    written["alternative_scenarios"] = p

    # 10. Interoperability tables (Section 8)
    proj_rows = [
        ("PRJ_001", "EST_SRICITY", "Tirupati STP Conveyance Line", 261.0, 278.5, 24, 31, "Delayed", "APIIC PMU (Mock)", DATA_STATUS),
        ("PRJ_002", "EST_ORVAKAL", "Kurnool STP Trunk Main", 72.8, 71.0, 18, 18, "On Track", "APIIC PMU (Mock)", DATA_STATUS),
        ("PRJ_003", "EST_KOPPARTHY", "Kadapa STP Reuse Pipeline", 39.2, 46.8, 12, 17, "Delayed", "APIIC PMU (Mock)", DATA_STATUS),
        ("PRJ_004", "EST_NAIDUPETA", "Nellore STP Rising Main", 179.7, 178.0, 20, 20, "On Track", "APIIC PMU (Mock)", DATA_STATUS),
        ("PRJ_005", "EST_HINDUPUR", "Gollapalli Pumping Station Upgrade", 24.5, 29.2, 10, 14, "At Risk", "APIIC PMU (Mock)", DATA_STATUS),
    ]
    df_proj = pd.DataFrame(
        proj_rows,
        columns=["project_id", "estate_id", "project_name", "planned_cost_Cr", "actual_cost_Cr", "planned_months", "projected_months", "status", "source", "data_status"],
    )
    p = output_dir / "project_progress.csv"
    df_proj.to_csv(p, index=False)
    written["project_progress"] = p

    bill_rows = [
        ("BILL_001", "EST_SRICITY", 38.5, 34.2, 4.3, 92.0, "APIIC Finance (Mock)", DATA_STATUS),
        ("BILL_002", "EST_ORVAKAL", 31.2, 22.8, 8.4, 78.0, "APIIC Finance (Mock)", DATA_STATUS),
        ("BILL_003", "EST_KOPPARTHY", 28.4, 21.0, 7.4, 68.0, "APIIC Finance (Mock)", DATA_STATUS),
        ("BILL_004", "EST_NAIDUPETA", 18.6, 16.5, 2.1, 88.0, "APIIC Finance (Mock)", DATA_STATUS),
        ("BILL_005", "EST_HINDUPUR", 14.2, 10.1, 4.1, 64.0, "APIIC Finance (Mock)", DATA_STATUS),
    ]
    df_bill = pd.DataFrame(
        bill_rows,
        columns=["billing_id", "estate_id", "billed_Cr_yr", "collected_Cr_yr", "arrears_Cr", "asset_utilisation_pct", "source", "data_status"],
    )
    p = output_dir / "billing_collections.csv"
    df_bill.to_csv(p, index=False)
    written["billing_collections"] = p

    land_rows = [
        ("EST_SRICITY", 120.0, 85.0, "Electronics / Auto / FMCG", "Y", "Land Bank Portal (Mock)", DATA_STATUS),
        ("EST_ORVAKAL", 450.0, 180.0, "Heavy Engg / Food / Pharma", "Y", "Land Bank Portal (Mock)", DATA_STATUS),
        ("EST_KOPPARTHY", 310.0, 140.0, "Electronics / Textiles / General", "Y", "Land Bank Portal (Mock)", DATA_STATUS),
        ("EST_NAIDUPETA", 210.0, 95.0, "Pharma / Chemicals / Logistics", "Y", "Land Bank Portal (Mock)", DATA_STATUS),
        ("EST_HINDUPUR", 95.0, 40.0, "Auto Components / Aerospace", "Y", "Land Bank Portal (Mock)", DATA_STATUS),
        ("EST_ATCHUTAPURAM", 260.0, 110.0, "Pharma / Petrochemicals", "Y", "Land Bank Portal (Mock)", DATA_STATUS),
    ]
    df_land = pd.DataFrame(
        land_rows,
        columns=["estate_id", "available_acres", "largest_contiguous_plot_acres", "sector_suitability", "road_power_ready", "source", "data_status"],
    )
    p = output_dir / "land_bank.csv"
    df_land.to_csv(p, index=False)
    written["land_bank"] = p

    inv_rows = [
        ("INV_001", "Apex Green Hydrogen Pvt Ltd", "Chemicals / Hydrogen", 8.0, 50.0, "Coastal preferred", "Investor Portal (Mock)", DATA_STATUS),
        ("INV_002", "Deccan Semiconductor Fab", "Electronics", 12.0, 75.0, "Tirupati / Kadapa", "Investor Portal (Mock)", DATA_STATUS),
        ("INV_003", "Rayalaseema Agro Processing", "Food Processing", 4.5, 35.0, "Kurnool / Kadapa", "Investor Portal (Mock)", DATA_STATUS),
    ]
    df_inv = pd.DataFrame(
        inv_rows,
        columns=["request_id", "investor_name", "sector", "required_water_MLD", "required_land_acres", "preferred_region", "source", "data_status"],
    )
    p = output_dir / "investor_requests.csv"
    df_inv.to_csv(p, index=False)
    written["investor_requests"] = p

    return written


if __name__ == "__main__":
    files = generate_all()
    print(f"Generated {len(files)} MOCK/ILLUSTRATIVE datasets in {DATA_DIR}:")
    for k, v in files.items():
        print(f"  - {k}: {v.name}")

"""
Extracts all structured tables and slide narratives from the 48-slide KPMG deck
(APIIC - Draft_CETP_Information.pdf) into data/deck/*.csv and data/deck/deck_narrative.json.
Every row carries slide_number, table_name, and a stable row_id for exact citation.
"""

import json
from pathlib import Path
import pandas as pd

DECK_DIR = Path(__file__).resolve().parent


def _write_csv(filename: str, rows: list[dict], slide_number: int, table_name: str):
    for i, r in enumerate(rows, start=1):
        r.setdefault("slide_number", slide_number)
        r.setdefault("table_name", table_name)
        r.setdefault("row_id", f"{filename.replace('.csv', '').upper()}_{i:02d}")
    df = pd.DataFrame(rows)
    cols = ["row_id", "slide_number", "table_name"] + [c for c in df.columns if c not in ("row_id", "slide_number", "table_name")]
    df[cols].to_csv(DECK_DIR / filename, index=False)


def build_all():
    # 1. deck_growth_outlook.csv (Slide 4)
    _write_csv("deck_growth_outlook.csv", [
        {"metric": "Industry Sector Contribution to AP GVA (FY24-25)", "value": "23.18%", "notes": "Socio-Economic-Survey-2024-25.pdf", "indicative_note": "Deck baseline"},
        {"metric": "Manufacturing GVA (FY24)", "value": "₹3.4 Lakh Crore", "notes": "Base year", "indicative_note": "Deck baseline"},
        {"metric": "Manufacturing GVA Target (FY29)", "value": "₹7.3 Lakh Crore", "notes": "16.5% CAGR over 5 years", "indicative_note": "Indicative target"},
        {"metric": "Manufacturing GVA Target (FY40)", "value": "₹39 Lakh Crore", "notes": "~11x expansion at 16.5% CAGR; water demand 4x", "indicative_note": "Indicative / subject to assumed conditions"},
        {"metric": "Sectoral Investment Share - Data Centres & IT", "value": "35%", "notes": "Highest sectoral share", "indicative_note": "Deck chart"},
        {"metric": "Sectoral Investment Share - Metals & Minerals", "value": "18%", "notes": "Heavy industry", "indicative_note": "Deck chart"},
        {"metric": "Sectoral Investment Share - Petroleum & Refining", "value": "14%", "notes": "Process water intensive", "indicative_note": "Deck chart"},
        {"metric": "Sectoral Investment Share - Electronics & Semiconductors", "value": "13%", "notes": "Ultrapure water intensive", "indicative_note": "Deck chart"},
        {"metric": "Sectoral Investment Share - Energy, Solar & Batteries", "value": "9%", "notes": "Clean energy", "indicative_note": "Deck chart"},
        {"metric": "Sectoral Investment Share - Pharma & Chemicals", "value": "5%", "notes": "High effluent treatment need", "indicative_note": "Deck chart"},
    ], slide_number=4, table_name="Industrial Growth & Sectoral Share")

    # 2. deck_demand.csv (Slide 6)
    _write_csv("deck_demand.csv", [
        {"estate": "Sri City", "demand_2026_MLD": 26.3, "demand_2027_MLD": 44.60, "demand_2040_BAU_MLD": 102.1, "demand_2040_rapid_MLD": 144.5, "deficit_2040_BAU_MLD": 94.1, "deficit_2040_rapid_MLD": 136.5, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Orvakal", "demand_2026_MLD": 29.0, "demand_2027_MLD": 42.00, "demand_2040_BAU_MLD": 112.6, "demand_2040_rapid_MLD": 159.3, "deficit_2040_BAU_MLD": 70.6, "deficit_2040_rapid_MLD": 117.3, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Kopparthy", "demand_2026_MLD": 25.6, "demand_2027_MLD": 46.00, "demand_2040_BAU_MLD": 99.3, "demand_2040_rapid_MLD": 140.4, "deficit_2040_BAU_MLD": 53.3, "deficit_2040_rapid_MLD": 94.4, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Naidupeta", "demand_2026_MLD": 21.0, "demand_2027_MLD": 21.00, "demand_2040_BAU_MLD": 81.5, "demand_2040_rapid_MLD": 115.3, "deficit_2040_BAU_MLD": 60.5, "deficit_2040_rapid_MLD": 94.3, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Hindupur", "demand_2026_MLD": 15.0, "demand_2027_MLD": 15.00, "demand_2040_BAU_MLD": 58.2, "demand_2040_rapid_MLD": 82.4, "deficit_2040_BAU_MLD": 43.2, "deficit_2040_rapid_MLD": 67.4, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Total", "demand_2026_MLD": 116.9, "demand_2027_MLD": 168.6, "demand_2040_BAU_MLD": 453.8, "demand_2040_rapid_MLD": 641.8, "deficit_2040_BAU_MLD": 321.8, "deficit_2040_rapid_MLD": 509.8, "indicative_note": "Indicative / subject to assumed conditions"},
    ], slide_number=6, table_name="Industrial Water Demand Assessment")

    # 3. deck_surface_sources.csv (Slides 10 & 12)
    _write_csv("deck_surface_sources.csv", [
        {"region": "Visakhapatnam Region", "source_name": "Yeleru Reservoir", "estate_mapped": "Vizag Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Visakhapatnam Region", "source_name": "Raiwada Reservoir", "estate_mapped": "Vizag Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Visakhapatnam Region", "source_name": "Tatapudi Reservoir", "estate_mapped": "Vizag Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Visakhapatnam Region", "source_name": "Meghadrigedda Reservoir", "estate_mapped": "Vizag Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Visakhapatnam Region", "source_name": "Kanithi Balancing Reservoir", "estate_mapped": "Vizag Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Visakhapatnam Region", "source_name": "Yeleru Left Main Canal", "estate_mapped": "Vizag Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Visakhapatnam Region", "source_name": "Polavaram Left Main Canal", "estate_mapped": "Vizag Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Amaravati Region", "source_name": "Srisailam Reservoir", "estate_mapped": "Amaravati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Amaravati Region", "source_name": "SPVB Reservoir", "estate_mapped": "Amaravati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Amaravati Region", "source_name": "Gandikota Reservoir", "estate_mapped": "Amaravati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Amaravati Region", "source_name": "Krishna Eastern Canal System", "estate_mapped": "Amaravati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Amaravati Region", "source_name": "Nagarjuna Sagar Right Canal", "estate_mapped": "Amaravati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Amaravati Region", "source_name": "Handri Neeva Sujala Sravanthi (HNSS) Canal", "estate_mapped": "Amaravati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Tirupati Region", "source_name": "Somasila Reservoir", "estate_mapped": "Tirupati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Tirupati Region", "source_name": "Telugu Ganga Canal", "estate_mapped": "Tirupati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Tirupati Region", "source_name": "Kandaleru-Poondi Canal", "estate_mapped": "Tirupati Cluster", "demand_2027_MLD": None, "available_water_MLD": "Tentative list", "demand_2040_MLD": None, "slide_number": 10, "table_name": "Major Surface Water Sources"},
        {"region": "Tirupati Region", "source_name": "Kandaleru Reservoir", "estate_mapped": "Sricity", "demand_2027_MLD": 44, "available_water_MLD": "Information Not Available", "demand_2040_MLD": 102.1, "slide_number": 12, "table_name": "Current Scenario for Tirupati Region"},
        {"region": "Tirupati Region", "source_name": "Srisailam Reservoir / Orvakal water supply", "estate_mapped": "Orvakal", "demand_2027_MLD": 42, "available_water_MLD": "60-80", "demand_2040_MLD": 112.6, "slide_number": 12, "table_name": "Current Scenario for Tirupati Region"},
        {"region": "Tirupati Region", "source_name": "SPVB Reservoir", "estate_mapped": "Kopparthy", "demand_2027_MLD": 46, "available_water_MLD": "40-50", "demand_2040_MLD": 99.3, "slide_number": 12, "table_name": "Current Scenario for Tirupati Region"},
        {"region": "Tirupati Region", "source_name": "Kandaleru Reservoir", "estate_mapped": "Naidupeta", "demand_2027_MLD": 21, "available_water_MLD": "Information Not Available", "demand_2040_MLD": 81.5, "slide_number": 12, "table_name": "Current Scenario for Tirupati Region"},
        {"region": "Tirupati Region", "source_name": "Gollapalli Reservoir", "estate_mapped": "Hindupur", "demand_2027_MLD": 15, "available_water_MLD": "Information Not Available", "demand_2040_MLD": 58.2, "slide_number": 12, "table_name": "Current Scenario for Tirupati Region"},
    ], slide_number=12, table_name="Surface Water Sources")

    # 4. deck_surface_constraints.csv (Slides 10 & 11)
    _write_csv("deck_surface_constraints.csv", [
        {"region": "Visakhapatnam", "topic": "VIWSCO BOOT Model", "detail": "VIWSCO water tariff ₹20/kL vs 50% net revenue sharing for other surface water sources", "slide_number": 10},
        {"region": "Visakhapatnam", "topic": "Vizag Water Stress & AI Hub", "detail": "Reliability declining due to water stress and priority irrigation; Google $15B AI hub faces scrutiny amid 70 MLD city water gap", "slide_number": 11},
        {"region": "Tirupati & Amaravati", "topic": "G.O.Ms.No.57 (01.11.2021)", "detail": "0.60 TMC (20 cusecs) allocated from RTTP Supply Scheme up to Mydukur for Mega Industrial Park at Kopparthy instead of Somasila", "slide_number": 11},
        {"region": "Tirupati & Amaravati", "topic": "Gandikota & GNSS Priority", "detail": "Water from Gandikota Reservoir is allocated to Galeru Nagari Sujala Sravanthi (GNSS) agricultural project, limiting industrial availability", "slide_number": 11},
        {"region": "Tirupati & Amaravati", "topic": "SPVB Lift Cost", "detail": "Industrial users rely on SPVB Reservoir, requiring lift-based conveyance and higher operating costs", "slide_number": 11},
        {"region": "Tirupati & Amaravati", "topic": "RTTP Infrastructure Constraint", "detail": "Rayalaseema Tank and Tank-Fed Projects (RTTP) depends on existing infrastructure creating capacity and operational constraints", "slide_number": 11},
    ], slide_number=11, table_name="Surface Water Constraints")

    # 5. deck_desal_assumptions.csv (Slide 15)
    _write_csv("deck_desal_assumptions.csv", [
        {"cost_component": "Capex for Seawater Desalination Plant", "estimate": "11.80 Cr/MLD", "reference": "Minjur, Nemmeli I&II, Perur, Manori, Dahej, Jamnagar, Thoothukudi SIPCOT, BARC-OSCOM, RIL; escalated at 3.65% p.a. to 2026", "indicative_note": "Indicative / subject to assumed conditions"},
        {"cost_component": "Capex for Conveyance", "estimate": "10.44 Cr/km", "reference": "VOC Port, Mullakadu, Nemmeli; CPI inflation 5.69% p.a. to 2026", "indicative_note": "Indicative / subject to assumed conditions"},
        {"cost_component": "Opex for Seawater Desalination Plant", "estimate": "0.48 Cr/MLD/yr", "reference": "Perur and BARC Kalpakkam desalination packages; escalated 3.65% p.a. to 2026", "indicative_note": "Indicative / subject to assumed conditions"},
        {"cost_component": "Opex for Conveyance", "estimate": "0.05 Cr/km/yr", "reference": "Perur 400 MLD transmission mains O&M; CPI 5.69% p.a. to 2026", "indicative_note": "Indicative / subject to assumed conditions"},
    ], slide_number=15, table_name="Desalination Planning Assumptions")

    # 6. deck_desal_scenarios.csv (Slide 16)
    _write_csv("deck_desal_scenarios.csv", [
        {"scenario": "Scenario -A", "capacity_MLD": 15, "distance_km": "15-25", "plant_capex_Cr": 177.05, "plant_opex_yr1_Cr": 7.19, "conveyance_capex_Cr": 208.86, "conveyance_opex_yr1_Cr": 1.03, "total_capex_Cr": 385.90, "total_opex_yr1_Cr": 8.22, "annual_revenue_120_80pct_Cr": 52.56, "breakeven_period": "Not Feasible (>25yrs)", "indicative_note": "Indicative / subject to assumed conditions"},
        {"scenario": "Scenario -B", "capacity_MLD": 25, "distance_km": "15-25", "plant_capex_Cr": 295.08, "plant_opex_yr1_Cr": 11.98, "conveyance_capex_Cr": 208.86, "conveyance_opex_yr1_Cr": 1.03, "total_capex_Cr": 503.94, "total_opex_yr1_Cr": 13.01, "annual_revenue_120_80pct_Cr": 87.60, "breakeven_period": "14-15 yrs", "indicative_note": "Indicative / subject to assumed conditions"},
        {"scenario": "Scenario -C", "capacity_MLD": 50, "distance_km": "15-25", "plant_capex_Cr": 590.16, "plant_opex_yr1_Cr": 23.97, "conveyance_capex_Cr": 208.86, "conveyance_opex_yr1_Cr": 1.03, "total_capex_Cr": 799.01, "total_opex_yr1_Cr": 25.00, "annual_revenue_120_80pct_Cr": 175.20, "breakeven_period": "9-10 yrs", "indicative_note": "Indicative / subject to assumed conditions"},
        {"scenario": "Scenario -D", "capacity_MLD": 100, "distance_km": "15-25", "plant_capex_Cr": 1180.31, "plant_opex_yr1_Cr": 47.93, "conveyance_capex_Cr": 208.86, "conveyance_opex_yr1_Cr": 1.03, "total_capex_Cr": 1389.17, "total_opex_yr1_Cr": 48.96, "annual_revenue_120_80pct_Cr": 350.40, "breakeven_period": "6-7 yrs", "indicative_note": "Indicative / subject to assumed conditions"},
    ], slide_number=16, table_name="Desalination Scenarios A-D")

    # 7. deck_reuse_types.csv (Slide 18)
    _write_csv("deck_reuse_types.csv", [
        {"reuse_type": "Type A", "name": "Municipal STP Reuse", "indicative_priority": "Priority 1", "infrastructure": "STP conveyance pipeline", "spv_institutions": "APIIC + ULB + Private Partner", "indicative_capex_Cr": "553", "annual_opex_Cr": "149", "net_revenue_Cr_yr": "226", "breakeven": "8-10 years", "incremental_net_rev_Cr": "~₹13 Cr.", "reuse_tariff_Rs_kL": "96", "indicative_note": "Indicative / subject to assumed conditions"},
        {"reuse_type": "Type B", "name": "Centralized CETP + STP Reuse", "indicative_priority": "Priority 4", "infrastructure": "Estate CETPs + reuse network (CETP & STP)", "spv_institutions": "APIIC + Industry Association + ULB + Private Partner", "indicative_capex_Cr": "815", "annual_opex_Cr": "69", "net_revenue_Cr_yr": "93-103", "breakeven": "8-9 years", "incremental_net_rev_Cr": "~5 Cr.-15 Cr.", "reuse_tariff_Rs_kL": "70-80", "indicative_note": "Indicative / subject to assumed conditions; Sri City & Naidupeta only"},
        {"reuse_type": "Type C", "name": "Decentralized CETP Reuse", "indicative_priority": "Priority 2", "infrastructure": "Central CETP + reuse network", "spv_institutions": "APIIC + Industry Association + Private Partner", "indicative_capex_Cr": "758", "annual_opex_Cr": "206", "net_revenue_Cr_yr": "222", "breakeven": "7-9 years", "incremental_net_rev_Cr": "~₹10 Cr.", "reuse_tariff_Rs_kL": "72-96", "indicative_note": "Indicative / subject to assumed conditions"},
        {"reuse_type": "Type D", "name": "Decentralized CETP + STP Reuse", "indicative_priority": "Priority 3", "infrastructure": "Central CETP + reuse network (CETP & STP)", "spv_institutions": "APIIC + Industry Association + ULB + Private Partner", "indicative_capex_Cr": "1311", "annual_opex_Cr": "208", "net_revenue_Cr_yr": "229", "breakeven": "7-9 years", "incremental_net_rev_Cr": "~₹16 Cr.", "reuse_tariff_Rs_kL": "96", "indicative_note": "Indicative / subject to assumed conditions"},
    ], slide_number=18, table_name="Reuse Types A-D Comparison")

    # 8. deck_opex_adjustment_rules.csv (Slide 20)
    _write_csv("deck_opex_adjustment_rules.csv", [
        {"category": "CAPEX", "rule": "Pipeline CAPEX", "value": "₹2 Cr/km + 40% additional infrastructure cost (intake, pumping, balancing, electrical, SCADA, TTRO, contingencies)"},
        {"category": "Base OPEX", "rule": "Base OPEX range", "value": "₹0.70-0.80 Cr/MLD-year (Demand >25 MLD: ₹0.70; Demand <25 MLD: ₹0.80)"},
        {"category": "Distance", "rule": "Pipeline <= 25 km", "value": "0% OPEX adjustment (factor 1.00)"},
        {"category": "Distance", "rule": "Pipeline 25-50 km", "value": "+10% OPEX adjustment (factor 1.10)"},
        {"category": "Distance", "rule": "Pipeline 50-100 km", "value": "+20% OPEX adjustment (factor 1.20)"},
        {"category": "Distance", "rule": "Pipeline > 100 km", "value": "+35% OPEX adjustment (factor 1.35)"},
        {"category": "Elevation", "rule": "Elevation <= 100 m", "value": "0% OPEX adjustment (factor 1.00)"},
        {"category": "Elevation", "rule": "Elevation rise 100-300 m", "value": "+15% OPEX adjustment (factor 1.15)"},
        {"category": "Elevation", "rule": "Elevation rise > 300 m", "value": "+30% OPEX adjustment (factor 1.30)"},
        {"category": "Elevation", "rule": "Elevation drop (gravity flow)", "value": "-25% OPEX adjustment (factor 0.75)"},
        {"category": "Tariff", "rule": "APIIC Fresh Water / Collection / STP+TTRO", "value": "Fresh ₹60/kL; Collection efficiency 80%; STP treated water (with TTRO) ₹20/kL"},
    ], slide_number=20, table_name="TWW Conveyance Assumptions & OPEX Rules")

    # 9. deck_stp_conveyance.csv (Slide 21)
    _write_csv("deck_stp_conveyance.csv", [
        {"estate": "Sricity", "demand_2027_MLD": 44, "source": "Kandaleru Reservoir", "role": "Primary", "supply_MLD": 24.0, "share_pct": 55, "distance_km": 152.58, "elevation_diff_m": -150.9, "capex_Cr": 0.0, "opex_Cr_yr": 19.4, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Sricity", "demand_2027_MLD": 44, "source": "Tirupati STP", "role": "Alternate", "supply_MLD": 20.0, "share_pct": 45, "distance_km": 93.2, "elevation_diff_m": -838.0, "capex_Cr": 261.0, "opex_Cr_yr": 12.6, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Orvakal", "demand_2027_MLD": 42, "source": "Srisailam Reservoir / Muchumarri / Orvakal", "role": "Primary", "supply_MLD": 32.0, "share_pct": 76, "distance_km": 53.07, "elevation_diff_m": 90.0, "capex_Cr": 0.0, "opex_Cr_yr": 30.7, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Orvakal", "demand_2027_MLD": 42, "source": "Kurnool STP", "role": "Alternate", "supply_MLD": 9.9, "share_pct": 24, "distance_km": 26.0, "elevation_diff_m": 110.0, "capex_Cr": 72.8, "opex_Cr_yr": 8.8, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Kopparthy", "demand_2027_MLD": 46, "source": "SPVB Reservoir", "role": "Primary", "supply_MLD": 26.0, "share_pct": 57, "distance_km": 57.0, "elevation_diff_m": 342.0, "capex_Cr": 0.0, "opex_Cr_yr": 32.4, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Kopparthy", "demand_2027_MLD": 46, "source": "Kadapa STP", "role": "Alternate", "supply_MLD": 20.0, "share_pct": 43, "distance_km": 14.0, "elevation_diff_m": 83.0, "capex_Cr": 39.2, "opex_Cr_yr": 14.0, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Naidupeta", "demand_2027_MLD": 21, "source": "Kandaleru Reservoir", "role": "Primary", "supply_MLD": 12.6, "share_pct": 60, "distance_km": 93.6, "elevation_diff_m": 100.0, "capex_Cr": 0.0, "opex_Cr_yr": 10.6, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Naidupeta", "demand_2027_MLD": 21, "source": "Nellore STP", "role": "Alternate", "supply_MLD": 8.4, "share_pct": 40, "distance_km": 64.17, "elevation_diff_m": 42.42, "capex_Cr": 179.7, "opex_Cr_yr": 7.1, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Hindupur", "demand_2027_MLD": 15, "source": "Gollapalli Reservoir", "role": "Primary", "supply_MLD": 15.0, "share_pct": 100, "distance_km": 46.74, "elevation_diff_m": 243.91, "capex_Cr": 0.0, "opex_Cr_yr": 13.3, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Total", "demand_2027_MLD": 168, "source": "All 5 Estates", "role": "Total", "supply_MLD": 168.0, "share_pct": 100, "distance_km": 600.0, "elevation_diff_m": 0.0, "capex_Cr": 553.0, "opex_Cr_yr": 149.0, "indicative_note": "Indicative / subject to assumed conditions"},
    ], slide_number=21, table_name="Type 1 Municipal STP Conveyance Plan")

    # 10. deck_stp_revenue.csv (Slide 22)
    _write_csv("deck_stp_revenue.csv", [
        {"estate": "Sricity", "demand_2027_MLD": 44, "s1_rev_Cr": 78.0, "s1_net_Cr": 60.0, "s2_sources": "Kandaleru 24 (55%) + Tirupati STP 20 (45%)", "s2_rev_96_Cr": 86.4, "s2_net_Cr": 62.0, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Orvakal", "demand_2027_MLD": 42, "s1_rev_Cr": 74.0, "s1_net_Cr": 53.0, "s2_sources": "Srisailam 32 (76%) + Kurnool STP 9.9 (24%)", "s2_rev_96_Cr": 78.1, "s2_net_Cr": 54.0, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Kopparthy", "demand_2027_MLD": 46, "s1_rev_Cr": 81.0, "s1_net_Cr": 52.0, "s2_sources": "SPVB 26 (57%) + Kadapa STP 20 (43%)", "s2_rev_96_Cr": 90.0, "s2_net_Cr": 59.0, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Naidupeta", "demand_2027_MLD": 21, "s1_rev_Cr": 37.0, "s1_net_Cr": 28.0, "s2_sources": "Kandaleru 12.6 (60%) + Nellore STP 8.4 (40%)", "s2_rev_96_Cr": 40.7, "s2_net_Cr": 29.0, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Hindupur", "demand_2027_MLD": 15, "s1_rev_Cr": 26.0, "s1_net_Cr": 20.0, "s2_sources": "Gollapalli 15 (100%)", "s2_rev_96_Cr": 26.3, "s2_net_Cr": 20.0, "indicative_note": "Indicative / subject to assumed conditions"},
        {"estate": "Total", "demand_2027_MLD": 168, "s1_rev_Cr": 295.0, "s1_net_Cr": 213.0, "s2_sources": "5 Estates Combined (+₹13 Cr gain)", "s2_rev_96_Cr": 321.0, "s2_net_Cr": 226.0, "indicative_note": "Indicative / subject to assumed conditions"},
    ], slide_number=22, table_name="Type 1 Scenario 1 vs Scenario 2 Revenue")

    # 11. deck_cetp_assumptions.csv (Slide 24)
    _write_csv("deck_cetp_assumptions.csv", [
        {"cost_component": "CETP Treatment CAPEX (1 MLD)", "value": "₹5.5 crore", "description": "Mid-point of ₹3-8 Cr/MLD biological treatment + UF/RO polishing"},
        {"cost_component": "Conveyance CAPEX (1 MLD)", "value": "₹2.0 crore", "description": "~30-40% of ETP CAPEX for greenfield pipework"},
        {"cost_component": "Total CAPEX (1 MLD)", "value": "₹7.5 crore", "description": "Combined CETP + conveyance CAPEX benchmark"},
        {"cost_component": "Treatment OPEX", "value": "₹37.5/m3", "description": "Mid-point of ₹15-60/m3 (power, chemicals, manpower, sludge)"},
        {"cost_component": "Conveyance OPEX", "value": "₹6/m3", "description": "15% OPEX for pumping and network O&M"},
        {"cost_component": "Total OPEX", "value": "₹43.5/m3", "description": "Combined treatment + conveyance OPEX"},
        {"cost_component": "Annual OPEX (1 MLD)", "value": "₹1.59 crore/year", "description": "Annualized 1 MLD CETP OPEX (ETP Plant Cost India 2025)"},
    ], slide_number=24, table_name="CETP Cost Assumptions")

    # 12. deck_cetp_economics.csv (Slides 26 & 29)
    _write_csv("deck_cetp_economics.csv", [
        {"model_type": "Type B (Centralized CETP+STP)", "estate": "Sricity", "demand_MLD": 44.6, "cetp_cap_MLD": 7.0, "recoverable_MLD": 7.0, "capex_Cr": None, "opex_Cr_yr": None, "rev_72_Cr": 65.0, "rev_96_or_80_Cr": 71.0, "breakeven": "8-9 yrs", "slide_number": 26, "indicative_note": "Indicative; ₹65 Cr @₹70/kL, ₹71 Cr @₹80/kL"},
        {"model_type": "Type B (Centralized CETP+STP)", "estate": "Naidupeta", "demand_MLD": 21.0, "cetp_cap_MLD": 3.0, "recoverable_MLD": 3.0, "capex_Cr": None, "opex_Cr_yr": None, "rev_72_Cr": 27.0, "rev_96_or_80_Cr": 31.0, "breakeven": "8-9 yrs", "slide_number": 26, "indicative_note": "Indicative; ₹27 Cr @₹70/kL, ₹31 Cr @₹80/kL"},
        {"model_type": "Type C (Decentralized CETP)", "estate": "Sri City", "demand_MLD": 44.6, "cetp_cap_MLD": 26.76, "recoverable_MLD": 20.07, "capex_Cr": 200.70, "opex_Cr_yr": 42.55, "rev_72_Cr": 52.74, "rev_96_or_80_Cr": 70.33, "breakeven": "~20 yrs (@72) / ~7 yrs (@96)", "slide_number": 29, "indicative_note": "Indicative / subject to assumed conditions"},
        {"model_type": "Type C (Decentralized CETP)", "estate": "Orvakal", "demand_MLD": 42.0, "cetp_cap_MLD": 25.20, "recoverable_MLD": 18.90, "capex_Cr": 189.00, "opex_Cr_yr": 40.07, "rev_72_Cr": 49.67, "rev_96_or_80_Cr": 66.23, "breakeven": "~20 yrs (@72) / ~7 yrs (@96)", "slide_number": 29, "indicative_note": "Indicative / subject to assumed conditions"},
        {"model_type": "Type C (Decentralized CETP)", "estate": "Kopparthy", "demand_MLD": 46.0, "cetp_cap_MLD": 27.60, "recoverable_MLD": 20.70, "capex_Cr": 207.00, "opex_Cr_yr": 43.88, "rev_72_Cr": 54.40, "rev_96_or_80_Cr": 72.53, "breakeven": "~20 yrs (@72) / ~7 yrs (@96)", "slide_number": 29, "indicative_note": "Indicative / subject to assumed conditions"},
        {"model_type": "Type C (Decentralized CETP)", "estate": "Naidupeta", "demand_MLD": 21.0, "cetp_cap_MLD": 12.60, "recoverable_MLD": 9.45, "capex_Cr": 94.50, "opex_Cr_yr": 20.03, "rev_72_Cr": 24.83, "rev_96_or_80_Cr": 33.11, "breakeven": "~20 yrs (@72) / ~7 yrs (@96)", "slide_number": 29, "indicative_note": "Indicative / subject to assumed conditions"},
        {"model_type": "Type C (Decentralized CETP)", "estate": "Hindupur", "demand_MLD": 15.0, "cetp_cap_MLD": 9.00, "recoverable_MLD": 6.75, "capex_Cr": 67.50, "opex_Cr_yr": 14.31, "rev_72_Cr": 17.74, "rev_96_or_80_Cr": 23.65, "breakeven": "~20 yrs (@72) / ~7 yrs (@96)", "slide_number": 29, "indicative_note": "Indicative / subject to assumed conditions"},
        {"model_type": "Type C (Decentralized CETP)", "estate": "Total", "demand_MLD": 168.6, "cetp_cap_MLD": 101.16, "recoverable_MLD": 75.87, "capex_Cr": 758.70, "opex_Cr_yr": 160.84, "rev_72_Cr": 199.39, "rev_96_or_80_Cr": 265.85, "breakeven": "~20 yrs (@72) / ~7 yrs (@96)", "slide_number": 29, "indicative_note": "Indicative; margin ₹38.54 Cr @72 vs ₹105.00 Cr @96"},
    ], slide_number=29, table_name="CETP Economics")

    # 13. deck_cetp_finance_impact.csv (Slide 30)
    _write_csv("deck_cetp_finance_impact.csv", [
        {"estate": "Sri City", "demand_2027_MLD": 44.60, "sA_om_Cr": 18.06, "sA_rev_Cr": 78.14, "sA_net_Cr": 60.08, "sB_tww_offset_MLD": 20.07, "sB_rev_fw_MLD": 24.53, "sB_om_fw_Cr": 9.93, "sB_net_fw_Cr": 33.04, "sB_net_tww_Cr": 27.78, "sB_total_net_Cr": 60.82},
        {"estate": "Orvakal", "demand_2027_MLD": 42.00, "sA_om_Cr": 20.16, "sA_rev_Cr": 73.58, "sA_net_Cr": 53.42, "sB_tww_offset_MLD": 18.90, "sB_rev_fw_MLD": 23.10, "sB_om_fw_Cr": 11.09, "sB_net_fw_Cr": 29.38, "sB_net_tww_Cr": 26.16, "sB_total_net_Cr": 55.54},
        {"estate": "Kopparthy", "demand_2027_MLD": 46.00, "sA_om_Cr": 28.70, "sA_rev_Cr": 80.59, "sA_net_Cr": 51.89, "sB_tww_offset_MLD": 20.70, "sB_rev_fw_MLD": 25.30, "sB_om_fw_Cr": 15.79, "sB_net_fw_Cr": 28.54, "sB_net_tww_Cr": 28.65, "sB_total_net_Cr": 57.19},
        {"estate": "Naidupeta", "demand_2027_MLD": 21.00, "sA_om_Cr": 8.82, "sA_rev_Cr": 36.79, "sA_net_Cr": 27.97, "sB_tww_offset_MLD": 9.45, "sB_rev_fw_MLD": 11.55, "sB_om_fw_Cr": 4.85, "sB_net_fw_Cr": 15.38, "sB_net_tww_Cr": 13.08, "sB_total_net_Cr": 28.46},
        {"estate": "Hindupur", "demand_2027_MLD": 15.00, "sA_om_Cr": 6.64, "sA_rev_Cr": 26.28, "sA_net_Cr": 19.64, "sB_tww_offset_MLD": 6.75, "sB_rev_fw_MLD": 8.25, "sB_om_fw_Cr": 3.65, "sB_net_fw_Cr": 10.80, "sB_net_tww_Cr": 9.34, "sB_total_net_Cr": 20.14},
        {"estate": "Total", "demand_2027_MLD": 168.60, "sA_om_Cr": 82.39, "sA_rev_Cr": 295.39, "sA_net_Cr": 213.00, "sB_tww_offset_MLD": 75.87, "sB_rev_fw_MLD": 92.73, "sB_om_fw_Cr": 45.31, "sB_net_fw_Cr": 117.15, "sB_net_tww_Cr": 105.00, "sB_total_net_Cr": 222.15},
    ], slide_number=30, table_name="Type 3 Financial Impact (100% TWW Offtake)")

    # 14. deck_type4_blend.csv (Slide 32)
    _write_csv("deck_type4_blend.csv", [
        {"estate": "Sri City", "fw_demand_2027_MLD": 44.60, "sD_rev_fw_MLD": 22.30, "sD_om_Cr": 52.98, "sD_rev_Cr": 115.58, "sD_net_Cr": 62.60},
        {"estate": "Orvakal", "fw_demand_2027_MLD": 42.00, "sD_rev_fw_MLD": 21.00, "sD_om_Cr": 52.01, "sD_rev_Cr": 108.84, "sD_net_Cr": 56.84},
        {"estate": "Kopparthy", "fw_demand_2027_MLD": 46.00, "sD_rev_fw_MLD": 23.00, "sD_om_Cr": 59.85, "sD_rev_Cr": 119.21, "sD_net_Cr": 59.36},
        {"estate": "Naidupeta", "fw_demand_2027_MLD": 21.00, "sD_rev_fw_MLD": 10.50, "sD_om_Cr": 25.33, "sD_rev_Cr": 54.42, "sD_net_Cr": 29.10},
        {"estate": "Hindupur", "fw_demand_2027_MLD": 15.00, "sD_rev_fw_MLD": 7.50, "sD_om_Cr": 17.63, "sD_rev_Cr": 38.87, "sD_net_Cr": 21.24},
        {"estate": "Total", "fw_demand_2027_MLD": 168.60, "sD_rev_fw_MLD": 84.30, "sD_om_Cr": 207.79, "sD_rev_Cr": 436.93, "sD_net_Cr": 229.13},
    ], slide_number=32, table_name="Type 4 Blend (50% FW + 45% CETP + 5% STP)")

    # 15. deck_case_studies.csv (Slides 34, 35, 36, 47)
    _write_csv("deck_case_studies.csv", [
        {"case_name": "Tirupur Textile CETPs (Tamil Nadu)", "model": "Industry-owned SPV ZLD", "scale": "~53,000 m3/day across 9 CETPs", "capex": "~₹420 Cr", "tariff_or_savings": ">90% recovery; OPEX recovered via member user charges", "key_lever": "Madras High Court & TNPCB ZLD mandate", "slide_number": 34},
        {"case_name": "Pali CETP (Rajasthan)", "model": "Cluster CETP Resource Recovery", "scale": "12 MLD serving ~215 textile units", "capex": "Not disclosed", "tariff_or_savings": "Salt recovery + 13,234 kWh/day energy savings (~US$0.48M/yr)", "key_lever": "SPCB/CPCB Bandi River pollution compliance", "slide_number": 34},
        {"case_name": "Nagpur (MahaGenCo)", "model": "BOT End-User PPP (30-yr)", "scale": "110 MLD wastewater to Koradi TPS", "capex": "~₹195 Cr (₹90 Cr JNNURM grant)", "tariff_or_savings": "₹3.4/m3 TWW vs ₹9.6/m3 freshwater; ₹15 Cr/yr paid to NMC", "key_lever": "Maharashtra mandates reuse within 50 km of ULBs", "slide_number": 35},
        {"case_name": "Chennai (CMWSSB)", "model": "15-yr DBO + Industrial Offtake", "scale": "30 MLD -> 120 MLD (727 MLD STP base)", "capex": "₹632 Cr (O&M ₹97.2 Cr/yr)", "tariff_or_savings": "Sold at ₹130/kL (₹270 Cr/yr rev); CPCL saved ₹12.6 Cr/yr", "key_lever": "Tamil Nadu mandatory industrial reuse policy", "slide_number": 36},
        {"case_name": "Gujarat Industrial Water 2050", "model": "Narmada+1 Reuse & Desal", "scale": "3,823 MLD -> 6,563-11,476 MLD; 2,371 MLD reuse", "capex": "₹2,160-3,460 Cr/yr opportunity", "tariff_or_savings": "Offset 1/3 of 2050 growth; only 27% currently recycle", "key_lever": "Smart metering, ZLD, PPP & innovation funding", "slide_number": 47},
    ], slide_number=34, table_name="Case Studies & Benchmarks")

    # 16. deck_business_models.csv (Slide 38)
    _write_csv("deck_business_models.csv", [
        {"business_model": "PPP - Hybrid Annuity (HAM)", "asset_ownership": "Public authority", "capex_funding": "Public authority + private investment", "opex_recovery": "Fixed annuity + variable performance payment", "risk_allocation": "Shared risk", "suitable_for": "Medium-large CETPs", "key_success_factor": "Stable long-term funding"},
        {"business_model": "Utility Service Model", "asset_ownership": "Special Purpose Utility Company", "capex_funding": "Equity + debt", "opex_recovery": "Volumetric wastewater tariff", "risk_allocation": "Utility bears operational risk", "suitable_for": "Industrial estates", "key_success_factor": "Professional management"},
        {"business_model": "Anchor Industry Model", "asset_ownership": "Large industry/consortium", "capex_funding": "Anchor industry funds major capex", "opex_recovery": "Member industries pay usage charges", "risk_allocation": "Anchor industry assumes majority risk", "suitable_for": "Textile and chemical clusters", "key_success_factor": "Strong credit support"},
        {"business_model": "Industry-Owned SPV (Cooperative)", "asset_ownership": "SPV formed by member industries", "capex_funding": "Industry + State/GoI grants + debt", "opex_recovery": "Monthly member charges", "risk_allocation": "Industries bear demand & compliance risk", "suitable_for": "Existing industrial clusters", "key_success_factor": "Strong member participation; transparent governance"},
        {"business_model": "PPP - DBFOT", "asset_ownership": "Public authority during concession", "capex_funding": "Private developer + viability support", "opex_recovery": "User fees + annuity", "risk_allocation": "Private operator bears performance risk", "suitable_for": "Large new CETPs (>20 MLD)", "key_success_factor": "Performance-linked contracts"},
    ], slide_number=38, table_name="Indicative Business Models")

    # 17. deck_ham_structure.csv (Slide 39)
    _write_csv("deck_ham_structure.csv", [
        {"parameter": "APIIC Upfront CAPEX Grant", "value": "40%", "detail": "Milestone-linked grant during construction (partly supported by member industries)"},
        {"parameter": "SPV / Private Player Share", "value": "60%", "detail": "SPV designs, builds, finances & operates WTP/SWDP/CETP/ETP"},
        {"parameter": "Concession Period", "value": "15-20 years", "detail": "Balance 60% CAPEX + interest + fixed O&M recovered via bi-annual annuities"},
        {"parameter": "Payment Mechanism", "value": "Output-linked", "detail": "Annuity payments tied to treated water/effluent quality and plant availability"},
    ], slide_number=39, table_name="Hybrid Annuity Model (HAM) Structure")

    # 18. deck_narrative.json (key messages across slides)
    narrative = {
        "source_document": "APIIC - Draft_CETP_Information.pdf (28 September 2026, KPMG)",
        "slides": {
            "1": "Title: Consulting Services for Sustainable & Circular Industrial Water Supply in Andhra Pradesh (APIIC).",
            "4": "Industry contributes 23.18% to AP GVA; Manufacturing GVA grows 11x (₹3.4L Cr FY24 to ₹39L Cr FY40 at 16.5% CAGR); water demand rises 4x.",
            "5": "Tirupati Economic Region houses water-intensive semiconductor/electronics estates in water-stressed areas with limited potable groundwater.",
            "6": "5 estates demand grows from 116.9 MLD (2026) and 168.6 MLD (2027) to 453.8 MLD (2040 BAU) and 641.8 MLD (2040 Rapid Growth).",
            "8": "Diversified water portfolio priority: 1. Surface Water, 2. Seawater Desalination, 3. Treated Wastewater Reuse, 4. Municipal Supply (emergency).",
            "10": "Surface sources mapped across Vizag (7), Amaravati (6), Tirupati (3); VIWSCO BOOT model at ₹20/kL vs 50% net revenue sharing.",
            "11": "G.O.Ms.No.57 allocates 0.60 TMC (20 cusecs) RTTP to Kopparthy; Gandikota committed to GNSS; SPVB requires costly lift.",
            "12": "Sri City, Naidupeta, Hindupur show 'Information Not Available' for surface water availability; Orvakal 60-80 MLD, Kopparthy 40-50 MLD.",
            "14": "Desalination projects in India (Jamnagar 100 MLD, Dahej 5-20 MLD, JNPA 200 MLD, CPCL 10 MLD, IREL 5 MLD).",
            "15": "Desalination assumptions: ₹11.80 Cr/MLD plant CAPEX, ₹10.44 Cr/km conveyance CAPEX, ₹0.48 Cr/MLD/yr plant OPEX.",
            "16": "Desalination scenarios A-D (15/25/50/100 MLD): 15 MLD not feasible (>25 yrs); 50 MLD breaks even in 9-10 yrs at ₹799.01 Cr CAPEX.",
            "18": "Reuse Types A-D comparison: Type A Priority 1 (₹553 Cr), Type C Priority 2 (₹758 Cr), Type D Priority 3 (₹1,311 Cr), Type B Priority 4 (₹815 Cr).",
            "20": "TWW conveyance assumptions: ₹2 Cr/km + 40% uplift, ₹0.70-0.80 Cr/MLD-yr OPEX, distance/elevation brackets, ₹60/kL fresh, 80% eff.",
            "21": "Type 1 STP conveyance across 5 estates: 600 km total, ₹553 Cr CAPEX, ₹149 Cr/yr OPEX.",
            "22": "Type 1 net revenue increases by +₹13 Cr/yr (₹213 Cr to ₹226 Cr) at ₹96/kL reuse tariff.",
            "24": "1 MLD CETP assumptions: ₹7.5 Cr total CAPEX (₹5.5 Cr plant + ₹2.0 Cr conveyance), ₹1.59 Cr/yr OPEX (₹43.5/m3).",
            "25-26": "Type 2 Centralized CETP+STP for Sri City & Naidupeta meets 40% demand via reuse, adding +₹5 Cr (@₹70/kL) to +₹15 Cr (@₹80/kL).",
            "28-30": "Type 3 Decentralized CETPs (101.16 MLD capacity, 75.87 MLD recoverable, ₹758.70 Cr CAPEX) yield +₹9 Cr net revenue gain at 100% TWW offtake.",
            "32": "Type 4 Blend (50% FW + 45% CETP + 5% STP) halves freshwater use to 84.30 MLD and adds +₹16 Cr/yr net revenue (₹229.13 Cr).",
            "34-36": "Case studies: Tirupur ZLD, Pali Resource Recovery, Nagpur MahaGenCo BOT (110 MLD), Chennai CMWSSB DBO (120 MLD).",
            "38-39": "5 business models; HAM recommended with 40% APIIC upfront grant, 60% SPV private CAPEX, 15-20 yr output-linked annuity.",
            "41-47": "Dedicated PMU support (12-24 months) and KPMG national/Gujarat 2050 credentials.",
        },
    }
    (DECK_DIR / "deck_narrative.json").write_text(json.dumps(narrative, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Generated 17 deck CSVs and deck_narrative.json in {DECK_DIR}")


if __name__ == "__main__":
    build_all()

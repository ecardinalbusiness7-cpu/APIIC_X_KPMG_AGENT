"""
Source reference builder and row-context lookup service for clickable source drill-down.
Every tool attaches `source_refs: [{ref_id, dataset, table_or_slide, row_id, columns, value}]`.
"""

import json
import math
from pathlib import Path
from typing import Any
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DECK_DIR = DATA_DIR / "deck"

DATASET_METADATA: dict[str, dict[str, str]] = {
    "estates.csv": {
        "layman_name": "Industrial Parks & Location Directory",
        "description": "Lists all APIIC industrial estates, their districts, and GPS coordinates (latitude/longitude) used for distance and routing calculations.",
    },
    "demand.csv": {
        "layman_name": "Estate Water Demand Forecasts (2026–2040)",
        "description": "Contains projected daily water demand (MLD) for each industrial park under Business-As-Usual (BAU) and Rapid Growth scenarios.",
    },
    "sources.csv": {
        "layman_name": "Water Sources & Net Available Supply",
        "description": "Tracks reservoirs, canals, STPs, and seawater sources across AP, including existing allocations and remaining net available MLD.",
    },
    "routes.csv": {
        "layman_name": "Pipeline Routes, Distances & Elevation",
        "description": "Stores pipeline distances (km), elevation lift (m), and existing infrastructure capacity between water sources and industrial estates.",
    },
    "tariffs.csv": {
        "layman_name": "Water Tariffs & Collection Efficiency",
        "description": "Defines standard freshwater (₹60/kL) and treated reuse water (₹96/kL) billing rates along with collection efficiency assumptions.",
    },
    "cost_benchmarks.csv": {
        "layman_name": "Engineering Cost Benchmarks (CAPEX & OPEX)",
        "description": "Standard unit construction and operating cost rates (per km of pipeline, pumping energy, treatment) from Schedule of Rates.",
    },
    "priority_rules.csv": {
        "layman_name": "Water Source Allocation Priority Rules",
        "description": "Defines the official ranking order in which water sources (reuse, surface, groundwater, desalination) are allocated.",
    },
    "groundwater_quality.csv": {
        "layman_name": "Groundwater Quality & TDS Zones",
        "description": "Records Total Dissolved Solids (TDS mg/L) and potability status for industrial estate groundwater zones.",
    },
    "alternative_scenarios.csv": {
        "layman_name": "Water Supply Scenario Comparison Table",
        "description": "Compares 7 infrastructure supply options (STP reuse, CETP, desalination) on CAPEX, OPEX, net revenue, and break-even years.",
    },
    "land_bank.csv": {
        "layman_name": "Available Industrial Land Bank",
        "description": "Lists total available acres, largest contiguous plot size, and sector suitability across APIIC industrial parks.",
    },
    "investor_requests.csv": {
        "layman_name": "Pending Investor Land & Water Requests",
        "description": "Tracks incoming industrial investor requirements for land (acres) and daily water supply (MLD).",
    },
    "billing_collections.csv": {
        "layman_name": "Water Billing, Arrears & Asset Utilisation",
        "description": "Tracks annual billed water revenue, overdue arrears (₹ Cr), and capacity utilisation across estates.",
    },
    "project_progress.csv": {
        "layman_name": "Infrastructure Project Delays & Cost Overruns",
        "description": "Monitors ongoing water infrastructure works, schedule delays (months), and CAPEX cost variances.",
    },
    "deck_demand.csv": {
        "layman_name": "KPMG Strategy Deck — Estate Demand Projections (Slide 6)",
        "description": "Extracted 2026, 2027, and 2040 BAU vs. Rapid Growth water demand figures from Slide 6 of the KPMG strategy deck.",
    },
    "deck_desal_scenarios.csv": {
        "layman_name": "KPMG Strategy Deck — Desalination Viability Scenarios (Slide 16)",
        "description": "Compares 15, 25, 50, and 100 MLD coastal desalination plants on CAPEX, OPEX, revenue at ₹120/kL, and payback period.",
    },
    "deck_desal_assumptions.csv": {
        "layman_name": "KPMG Strategy Deck — Desalination Unit Cost Assumptions (Slide 15)",
        "description": "Unit plant CAPEX (₹11.80 Cr/MLD), conveyance CAPEX (₹10.44 Cr/km), and O&M rates used in desalination modelling.",
    },
    "deck_reuse_types.csv": {
        "layman_name": "KPMG Strategy Deck — Wastewater Reuse Models A–D (Slide 18)",
        "description": "Compares Municipal STP Reuse (Type A), Centralised CETP+STP (Type B), Decentralized CETP (Type C), and Hybrid (Type D).",
    },
    "deck_cetp_economics.csv": {
        "layman_name": "KPMG Strategy Deck — Estate CETP Reuse Economics (Slide 29)",
        "description": "Estate-by-estate CETP capacity, recoverable reuse MLD, CAPEX, OPEX, and revenue margins at ₹72/kL vs. ₹96/kL.",
    },
    "deck_opex_adjustment_rules.csv": {
        "layman_name": "KPMG Strategy Deck — OPEX Cost Adjustment Rules (Slide 20)",
        "description": "Defines how distance, elevation lift, and power/chemical cost shocks adjust annual treatment and pumping OPEX.",
    },
    "deck_surface_sources.csv": {
        "layman_name": "KPMG Strategy Deck — Surface Water Availability (Slide 12)",
        "description": "Summarizes surface water availability in MLD by estate from Slide 12, including 'Information Not Available' gaps.",
    },
    "deck_surface_constraints.csv": {
        "layman_name": "KPMG Strategy Deck — Surface Water Allocation & G.O. Constraints",
        "description": "Documents government orders (G.O.Ms.No.57), GNSS irrigation priorities, and lift-based supply constraints.",
    },
    "deck_business_models.csv": {
        "layman_name": "KPMG Strategy Deck — PPP & Delivery Business Models (Slide 38)",
        "description": "Compares BOT, DBO, HAM, DBFOT, and SPV models on ownership, funding, risk sharing, and suitability.",
    },
    "deck_ham_structure.csv": {
        "layman_name": "KPMG Strategy Deck — Hybrid Annuity Model (HAM) 40/60 Structure (Slide 39)",
        "description": "Details the 40% APIIC upfront grant and 60% SPV annuity payment structure over a 15–20 year concession.",
    },
    "deck_narrative.json": {
        "layman_name": "KPMG Strategy Deck — Key Slide Finding",
        "description": "Plain-language summary of a specific slide from the 48-slide KPMG industrial water strategy presentation.",
    },
    "ap_water_scenario.csv": {
        "layman_name": "Andhra Pradesh Water Ecosystem & Official Statistics",
        "description": "Verified AP reservoir capacities, CGWB groundwater assessment, IMD rainfall, JJM drinking water, irrigation ayacut, and sectoral demand.",
    },
    "ap_water_faqs.csv": {
        "layman_name": "Curated AP Water & Dataset FAQs (50 Q&As)",
        "description": "Structured beginner-to-moderate Q&As covering AP water resources and all expanded APIIC datasets.",
    },
    "FAQ_BANK.csv": {
        "layman_name": "APIIC & Water Strategy FAQ Bank (639 Verified Q&As)",
        "description": "Verified question-and-answer knowledge base covering the 48-slide water strategy deck and live APIIC service datasets.",
    },
    "deck_case_studies.csv": {
        "layman_name": "KPMG Strategy Deck — Indian Industrial Reuse Case Studies (Slides 34–37)",
        "description": "Benchmarks from Tirupur, Pali, Nagpur, Chennai (CMWSSB), and Gujarat industrial water reuse projects.",
    },
}


def _clean_val(val: Any) -> Any:
    if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
        return None
    return val


def make_ref(
    ref_id: str,
    dataset: str,
    table_or_slide: str,
    row_id: str,
    columns: list[str],
    value: Any,
) -> dict[str, Any]:
    return {
        "ref_id": ref_id,
        "dataset": dataset,
        "table_or_slide": table_or_slide,
        "row_id": row_id,
        "columns": columns,
        "value": _clean_val(value),
    }


def _resolve_dataset_path(dataset: str) -> Path | None:
    safe_name = Path(dataset).name
    candidates = [safe_name] if safe_name.endswith((".csv", ".json")) else [f"{safe_name}.csv", f"{safe_name}.json"]
    for name in candidates:
        for folder in (DECK_DIR, DATA_DIR, ROOT_DIR / "docs"):
            cand = folder / name
            if cand.exists():
                return cand
    return None


def _build_exact_excerpt(rec: dict[str, Any], path: Path) -> str:
    skip = {"row_id", "table_name", "slide_number"}
    parts = [f"{k}: {v}" for k, v in rec.items() if k not in skip and v is not None and str(v).strip() != ""]
    prefix = f"Slide {rec['slide_number']} ({rec.get('table_name', path.name)})" if rec.get("slide_number") else path.name
    return f"{prefix} — " + "; ".join(parts[:8])


def get_source_row_context(dataset: str, row_id: str, window: int = 12) -> dict[str, Any]:
    """Return target row, layman metadata, and CSV rows (or single layman slide point for JSON)."""
    path = _resolve_dataset_path(dataset)
    if path is None:
        return {"error": f"Dataset '{dataset}' not found", "dataset": dataset, "row_id": row_id, "rows": []}

    meta = DATASET_METADATA.get(path.name, {})
    layman_name = meta.get("layman_name", path.name.replace("_", " ").replace(".csv", "").replace(".json", "").title())
    description = meta.get("description", f"Structured dataset stored in {path.name}.")

    # Layman single-point handling for JSON files (never return raw JSON dump)
    if path.suffix == ".json":
        raw = json.loads(path.read_text(encoding="utf-8"))
        source_doc = raw.get("source_document", "APIIC - Draft_CETP_Information.pdf (KPMG)") if isinstance(raw, dict) else path.name
        slides = raw.get("slides", {}) if isinstance(raw, dict) else {}
        norm_id = str(row_id).upper().replace("SLIDE_", "").replace("SL", "").lstrip("0") or "1"

        matched_key = None
        if str(row_id) in slides:
            matched_key = str(row_id)
        elif norm_id in slides:
            matched_key = norm_id
        else:
            for k in slides:
                if norm_id in str(k):
                    matched_key = str(k)
                    break
        if matched_key is None and slides:
            matched_key = next(iter(slides.keys()))

        slide_text = slides.get(matched_key, "Summary point extracted from the KPMG Strategy Deck.")
        return {
            "dataset": path.name,
            "is_json": True,
            "layman_name": f"{layman_name} (Slide {matched_key})",
            "description": description,
            "document_name": source_doc,
            "slide_number": matched_key,
            "table_name": f"Slide {matched_key}",
            "table_or_slide": f"Slide {matched_key}",
            "target_row_id": str(row_id),
            "row_id": f"SL{matched_key}",
            "exact_excerpt": slide_text,
            "columns": ["Slide", "Key Finding"],
            "rows": [{"Slide": f"Slide {matched_key}", "Key Finding": slide_text}],
            "highlight_index": 0,
            "total_rows": len(slides),
        }

    df = pd.read_csv(path)
    df_clean = df.where(pd.notna(df), None)
    records = df_clean.to_dict(orient="records")

    target_idx = None
    id_cols = ["record_id", "faq_id", "row_id", "estate_id", "source_id", "scenario_id", "billing_id", "project_id", "request_id", "zone_id", "water_type", "item"]
    for idx, rec in enumerate(records):
        for col in id_cols:
            if col in rec and str(rec[col]) == str(row_id):
                target_idx = idx
                break
        if target_idx is not None:
            break

    if target_idx is None and str(row_id).startswith("ROW_"):
        try:
            r_num = int(str(row_id).split("_", 1)[1]) - 1
            if 0 <= r_num < len(records):
                target_idx = r_num
        except ValueError:
            pass

    if target_idx is None:
        target_idx = 0 if records else None

    if target_idx is None:
        return {
            "dataset": path.name,
            "is_json": False,
            "layman_name": layman_name,
            "description": description,
            "document_name": path.name,
            "table_or_slide": path.name,
            "target_row_id": row_id,
            "row_id": str(row_id),
            "exact_excerpt": "No rows available in dataset.",
            "columns": list(df.columns),
            "rows": [],
            "highlight_index": -1,
        }

    start = max(0, target_idx - window)
    end = min(len(records), target_idx + window + 1)
    sliced = records[start:end]
    highlight_index = target_idx - start

    target_rec = records[target_idx]
    is_deck = path.parent.name == "deck"
    slide_num = target_rec.get("slide_number")
    table_name = target_rec.get("table_name", "")
    document_name = (
        f"APIIC - Draft_CETP_Information.pdf (Slide {slide_num}) · {path.name}"
        if is_deck and slide_num is not None
        else f"data/{path.name}"
    )
    slide_info = f"Slide {slide_num} — {table_name}" if slide_num is not None else path.name

    return {
        "dataset": path.name,
        "is_json": False,
        "layman_name": layman_name,
        "description": description,
        "document_name": document_name,
        "slide_number": slide_num,
        "table_name": table_name,
        "table_or_slide": slide_info,
        "target_row_id": str(row_id),
        "row_id": str(row_id),
        "exact_excerpt": _build_exact_excerpt(target_rec, path),
        "columns": list(df.columns),
        "rows": sliced,
        "highlight_index": highlight_index,
        "total_rows": len(records),
    }

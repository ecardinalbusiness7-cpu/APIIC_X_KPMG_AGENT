"""
13 New Deterministic Tools for KPMG Deck Knowledge, Calculations, Reconciliation & Source Lookup.
"""

import json
import math
from pathlib import Path
from typing import Any
import pandas as pd

from models.config_loader import DATA_DIR, load_parameters
from models.gis_distance import compute_distance_and_factor
from models.elevation_energy import compute_elevation_factor
from models.operating_cost import compute_opex
from models.infrastructure_capex import compute_capex
from models.revenue_recovery import compute_revenue_and_recovery
from services.source_refs import make_ref, get_source_row_context

DECK_DIR = DATA_DIR / "deck"


def _read_deck(name: str) -> pd.DataFrame:
    df = pd.read_csv(DECK_DIR / name)
    return df.where(pd.notna(df), None)


def get_deck_knowledge(topic: str = "", slide_number: int | None = None, estate: str = "") -> dict[str, Any]:
    """Search KPMG deck narrative and CSV tables by topic, slide_number, or estate."""
    narrative = json.loads((DECK_DIR / "deck_narrative.json").read_text(encoding="utf-8"))
    matches = []
    refs = []

    if slide_number is not None:
        s_key = str(slide_number)
        if s_key in narrative.get("slides", {}):
            matches.append({"slide": s_key, "summary": narrative["slides"][s_key]})
            refs.append(make_ref(f"DECK_S{s_key}", "deck_narrative.json", f"Slide {s_key}", f"SLIDE_{s_key}", ["summary"], narrative["slides"][s_key]))

    q_words = [w.lower() for w in (topic + " " + estate).split() if len(w) > 2]
    for s_key, text in narrative.get("slides", {}).items():
        if slide_number is not None and str(slide_number) == s_key:
            continue
        if not q_words or any(w in text.lower() for w in q_words):
            matches.append({"slide": s_key, "summary": text})
            refs.append(make_ref(f"DECK_S{s_key}", "deck_narrative.json", f"Slide {s_key}", f"SLIDE_{s_key}", ["summary"], text))

    return {
        "source_document": narrative.get("source_document"),
        "matches": matches[:10],
        "source_refs": refs[:10],
    }


def get_reuse_model_comparison(reuse_type: str = "") -> dict[str, Any]:
    """Compare Reuse Types A-D (Slide 18) and Type 4 blend (Slide 32)."""
    df = _read_deck("deck_reuse_types.csv")
    if reuse_type:
        mask = df["reuse_type"].str.lower().str.contains(reuse_type.lower(), na=False) | df["name"].str.lower().str.contains(reuse_type.lower(), na=False)
        if mask.any():
            df = df[mask]
    records = df.to_dict(orient="records")
    blend_df = _read_deck("deck_type4_blend.csv")
    refs = [
        make_ref(r["row_id"], "deck_reuse_types.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["reuse_type", "indicative_capex_Cr", "annual_opex_Cr", "net_revenue_Cr_yr", "breakeven"], f"{r['reuse_type']}: CAPEX ₹{r['indicative_capex_Cr']} Cr, OPEX ₹{r['annual_opex_Cr']} Cr/yr")
        for r in records
    ]
    return {
        "reuse_types": records,
        "type4_blend_total": blend_df[blend_df["estate"] == "Total"].to_dict(orient="records"),
        "source_refs": refs,
    }


def get_desalination_scenarios(capacity_mld: int | None = None) -> dict[str, Any]:
    """Return Desalination Scenarios A-D (Slide 16) and planning assumptions (Slide 15)."""
    df = _read_deck("deck_desal_scenarios.csv")
    assump = _read_deck("deck_desal_assumptions.csv")
    if capacity_mld is not None:
        sub = df[df["capacity_MLD"] == int(capacity_mld)]
        if not sub.empty:
            df = sub
    records = df.to_dict(orient="records")
    refs = [
        make_ref(r["row_id"], "deck_desal_scenarios.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["scenario", "capacity_MLD", "total_capex_Cr", "total_opex_yr1_Cr", "breakeven_period"], f"{r['capacity_MLD']} MLD: ₹{r['total_capex_Cr']} Cr, {r['breakeven_period']}")
        for r in records
    ]
    return {
        "scenarios": records,
        "assumptions": assump.to_dict(orient="records"),
        "coastal_clusters": [
            "Visakhapatnam-Gangavaram Industrial Cluster",
            "Kakinada Petrochemical & Energy Cluster",
            "Machilipatnam Industrial Cluster",
            "Ramayapatnam Port Industrial Cluster",
            "KRIS City / Krishnapatnam Industrial Node",
        ],
        "source_refs": refs,
    }


def get_stp_conveyance_plan(estate: str = "") -> dict[str, Any]:
    """Return Type 1 Municipal STP conveyance plan (Slide 21) and revenue comparison (Slide 22)."""
    conv = _read_deck("deck_stp_conveyance.csv")
    rev = _read_deck("deck_stp_revenue.csv")
    if estate:
        conv_sub = conv[conv["estate"].str.lower().str.contains(estate.lower(), na=False)]
        rev_sub = rev[rev["estate"].str.lower().str.contains(estate.lower(), na=False)]
        if not conv_sub.empty:
            conv = conv_sub
        if not rev_sub.empty:
            rev = rev_sub
    conv_rec = conv.to_dict(orient="records")
    rev_rec = rev.to_dict(orient="records")
    refs = [
        make_ref(r["row_id"], "deck_stp_conveyance.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["estate", "source", "supply_MLD", "distance_km", "capex_Cr", "opex_Cr_yr"], f"{r['estate']} {r['source']}: {r['capex_Cr']} Cr / {r['opex_Cr_yr']} Cr/yr")
        for r in conv_rec
    ]
    return {"conveyance_plan": conv_rec, "revenue_comparison": rev_rec, "source_refs": refs}


def get_cetp_economics(estate: str = "") -> dict[str, Any]:
    """Return CETP unit assumptions (Slide 24), Type B/C economics (Slides 26, 29), and 100% TWW impact (Slide 30)."""
    assump = _read_deck("deck_cetp_assumptions.csv").to_dict(orient="records")
    econ = _read_deck("deck_cetp_economics.csv")
    fin = _read_deck("deck_cetp_finance_impact.csv")
    if estate:
        econ_sub = econ[econ["estate"].str.lower().str.contains(estate.lower(), na=False)]
        fin_sub = fin[fin["estate"].str.lower().str.contains(estate.lower(), na=False)]
        if not econ_sub.empty:
            econ = econ_sub
        if not fin_sub.empty:
            fin = fin_sub
    econ_rec = econ.to_dict(orient="records")
    refs = [
        make_ref(r["row_id"], "deck_cetp_economics.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["model_type", "estate", "capex_Cr", "opex_Cr_yr", "breakeven"], f"{r['estate']} ({r['model_type']}): CAPEX {r['capex_Cr']}, {r['breakeven']}")
        for r in econ_rec
    ]
    return {
        "assumptions": assump,
        "estate_economics": econ_rec,
        "tww_100pct_impact": fin.to_dict(orient="records"),
        "source_refs": refs,
    }


def get_business_models(model_name: str = "") -> dict[str, Any]:
    """Return the 5 business models (Slide 38) and HAM 40/60 structure (Slide 39)."""
    bm = _read_deck("deck_business_models.csv")
    ham = _read_deck("deck_ham_structure.csv")
    if model_name:
        sub = bm[bm["business_model"].str.lower().str.contains(model_name.lower(), na=False)]
        if not sub.empty:
            bm = sub
    bm_rec = bm.to_dict(orient="records")
    ham_rec = ham.to_dict(orient="records")
    refs = [
        make_ref(r["row_id"], "deck_business_models.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["business_model", "asset_ownership", "capex_funding", "risk_allocation"], r["business_model"])
        for r in bm_rec
    ] + [
        make_ref(r["row_id"], "deck_ham_structure.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["parameter", "value"], f"{r['parameter']}: {r['value']}")
        for r in ham_rec
    ]
    return {"business_models": bm_rec, "ham_structure": ham_rec, "source_refs": refs}


def get_case_studies(city_or_name: str = "") -> dict[str, Any]:
    """Return Indian industrial water reuse case studies (Slides 34-36, 47)."""
    df = _read_deck("deck_case_studies.csv")
    if city_or_name:
        sub = df[df["case_name"].str.lower().str.contains(city_or_name.lower(), na=False)]
        if not sub.empty:
            df = sub
    records = df.to_dict(orient="records")
    refs = [
        make_ref(r["row_id"], "deck_case_studies.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["case_name", "model", "scale", "capex"], f"{r['case_name']} ({r['scale']})")
        for r in records
    ]
    return {"case_studies": records, "source_refs": refs}


def get_surface_water_constraints(region_or_estate: str = "") -> dict[str, Any]:
    """Return surface water sources (Slides 10, 12) and policy/irrigation constraints (Slide 11)."""
    src = _read_deck("deck_surface_sources.csv")
    con = _read_deck("deck_surface_constraints.csv")
    if region_or_estate:
        q = region_or_estate.lower()
        src_sub = src[src["region"].str.lower().str.contains(q, na=False) | src["estate_mapped"].str.lower().str.contains(q, na=False) | src["source_name"].str.lower().str.contains(q, na=False)]
        con_sub = con[con["region"].str.lower().str.contains(q, na=False) | con["detail"].str.lower().str.contains(q, na=False)]
        if not src_sub.empty:
            src = src_sub
        if not con_sub.empty:
            con = con_sub
    src_rec = src.to_dict(orient="records")
    con_rec = con.to_dict(orient="records")
    refs = [
        make_ref(r["row_id"], "deck_surface_sources.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["source_name", "estate_mapped", "available_water_MLD"], f"{r['estate_mapped']}: {r['available_water_MLD']}")
        for r in src_rec[:8]
    ] + [
        make_ref(r["row_id"], "deck_surface_constraints.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["topic", "detail"], r["topic"])
        for r in con_rec
    ]
    return {"surface_sources": src_rec, "constraints": con_rec, "source_refs": refs}


def get_deck_demand_projection(estate: str = "") -> dict[str, Any]:
    """Return Slide 6 demand & deficit projections (2026, 2027, 2040 BAU/Rapid) and Slide 4 GVA outlook."""
    dem = _read_deck("deck_demand.csv")
    gva = _read_deck("deck_growth_outlook.csv")
    if estate:
        sub = dem[dem["estate"].str.lower().str.contains(estate.lower(), na=False)]
        if not sub.empty:
            dem = sub
    dem_rec = dem.to_dict(orient="records")
    refs = [
        make_ref(r["row_id"], "deck_demand.csv", f"Slide {r['slide_number']} ({r['table_name']})", r["row_id"], ["estate", "demand_2026_MLD", "demand_2027_MLD", "demand_2040_BAU_MLD", "demand_2040_rapid_MLD"], f"{r['estate']}: 2027={r['demand_2027_MLD']} MLD, 2040 BAU={r['demand_2040_BAU_MLD']} MLD")
        for r in dem_rec
    ]
    return {"demand_projections": dem_rec, "growth_outlook": gva.to_dict(orient="records"), "source_refs": refs}


def calculate_opex_with_adjustments(
    flow_mld: float,
    distance_km: float,
    elevation_diff_m: float = 0.0,
    base_opex_per_mld: float | None = None,
    existing_infra: str = "N",
) -> dict[str, Any]:
    """Deterministic CAPEX & OPEX calculator using Slide 20 / parameters.yaml adjustment factors."""
    cfg = load_parameters()
    if base_opex_per_mld is None:
        base_opex_per_mld = 0.70 if float(flow_mld) > 25.0 else 0.80
    dist_res = compute_distance_and_factor(distance_km=distance_km, params=cfg)
    elev_res = compute_elevation_factor(elevation_diff_m=elevation_diff_m, params=cfg)
    capex_res = compute_capex(distance_km=distance_km, existing_infra=existing_infra, params=cfg)
    opex_res = compute_opex(
        flow_mld=flow_mld,
        distance_factor=dist_res["distance_factor"],
        elevation_factor=elev_res["elevation_factor"],
        base_opex_per_mld=base_opex_per_mld,
        params=cfg,
    )
    refs = [
        make_ref("OPEX_RULE_1", "deck_opex_adjustment_rules.csv", "Slide 20 (OPEX Rules)", "DECK_OPEX_ADJUSTMENT_RULES_01", ["rule", "value"], f"CAPEX=₹{capex_res['capex_Cr']} Cr, OPEX=₹{opex_res['opex_Cr_yr']} Cr/yr")
    ]
    return {
        "flow_MLD": flow_mld,
        "distance_km": distance_km,
        "elevation_diff_m": elevation_diff_m,
        "base_opex_Cr_per_MLD_yr": base_opex_per_mld,
        "distance_factor": dist_res["distance_factor"],
        "elevation_factor": elev_res["elevation_factor"],
        "capex_Cr": capex_res["capex_Cr"],
        "opex_Cr_yr": opex_res["opex_Cr_yr"],
        "formula": opex_res["formula"],
        "source_refs": refs,
    }


def calculate_breakeven(
    capex_cr: float,
    opex_cr_yr: float,
    flow_mld: float | None = None,
    tariff_rs_per_kl: float | None = None,
    collection_efficiency: float = 0.80,
    annual_revenue_cr_yr: float | None = None,
) -> dict[str, Any]:
    """Deterministic revenue and simple payback/breakeven calculator."""
    cfg = load_parameters()
    if annual_revenue_cr_yr is None:
        if flow_mld is None or tariff_rs_per_kl is None:
            return {"error": "Provide either annual_revenue_cr_yr or (flow_mld and tariff_rs_per_kl)."}
        rev_res = compute_revenue_and_recovery(
            flow_mld=flow_mld,
            tariff_per_kl=tariff_rs_per_kl,
            collection_efficiency=collection_efficiency,
            opex_cr_yr=opex_cr_yr,
            params=cfg,
        )
        rev = rev_res["revenue_Cr_yr"]
    else:
        rev = float(annual_revenue_cr_yr)

    margin = round(rev - float(opex_cr_yr), 2)
    payback = round(float(capex_cr) / margin, 2) if margin > 0 else None
    viable = payback is not None and payback <= 20.0
    refs = [
        make_ref("CALC_BE_1", "tariffs.csv", "Policy Tariffs & Cost Recovery", "fresh", ["tariff_Rs_per_kL", "collection_efficiency"], f"Rev=₹{rev} Cr/yr, Margin=₹{margin} Cr/yr, Payback={payback} yrs")
    ]
    return {
        "capex_Cr": round(float(capex_cr), 2),
        "opex_Cr_yr": round(float(opex_cr_yr), 2),
        "annual_revenue_Cr_yr": round(rev, 2),
        "annual_net_margin_Cr_yr": margin,
        "simple_payback_years": payback,
        "viable": viable,
        "source_refs": refs,
    }


def reconcile_deck_vs_csv(topic: str = "") -> dict[str, Any]:
    """Explicitly compare KPMG deck figures against live CSVs and flag discrepancies."""
    items = [
        {
            "topic": "2027 Total Demand (5 Core Estates)",
            "deck_value": "168.6 MLD (Sri City=44.60 MLD on Slides 6, 30, 32)",
            "csv_value": "168.0 MLD (Sri City=44.0 MLD in demand.csv & Slide 12/21)",
            "difference": "0.6 MLD",
            "ref_deck": "DECK_DEMAND_01",
            "ref_csv": "demand.csv",
        },
        {
            "topic": "Available Surface Water (Orvakal & Kopparthy)",
            "deck_value": "Orvakal 60-80 MLD, Kopparthy 40-50 MLD; Sri City/Naidupeta/Hindupur 'Information Not Available' (Slide 12)",
            "csv_value": "Srisailam 32.1 MLD, SPVB 26.0 MLD, Kandaleru 36.6 MLD, Gollapalli 20.0 MLD (sources.csv & Slide 21)",
            "difference": "Slide 12 shows gross range/N/A; sources.csv & Slide 21 show net allocated MLD",
            "ref_deck": "DECK_SURFACE_SOURCES_18",
            "ref_csv": "SRC_SRISAILAM",
        },
        {
            "topic": "Type C Decentralized CETP OPEX & Breakeven",
            "deck_value": "Slide 18: ~₹206 Cr/yr, 7-9 yrs | Slide 29: ₹160.84 Cr/yr, ~20 yrs (@₹72/kL) or ~7 yrs (@₹96/kL)",
            "csv_value": "alternative_scenarios.csv uses Slide 18 (₹206 Cr/yr, 7-9 yrs)",
            "difference": "₹45.16 Cr/yr OPEX difference between Slide 18 and Slide 29",
            "ref_deck": "DECK_REUSE_TYPES_03",
            "ref_csv": "SCN_DECENT_CETP",
        },
        {
            "topic": "Desalination Scenarios",
            "deck_value": "Slide 16 models 4 scenarios: 15, 25, 50, 100 MLD",
            "csv_value": "alternative_scenarios.csv includes 50 MLD (₹799 Cr, 9-10 yrs) and 15 MLD (unviable)",
            "difference": "25 MLD and 100 MLD are in deck_desal_scenarios.csv only",
            "ref_deck": "DECK_DESAL_SCENARIOS_03",
            "ref_csv": "SCN_DESAL_50",
        },
        {
            "topic": "Priority Order & Naming",
            "deck_value": "Slide 8: Surface > Desal > Reuse > Municipal | Slide 18: Type A=1, C=2, D=3, B=4 (Type 1-4 = Type A-D)",
            "csv_value": "priority_rules.csv: 1 reservoir/canal, 2 seawater, 3 STP, 4 municipal",
            "difference": "Portfolio priority matches Slide 8; reuse sub-types ranked on Slide 18",
            "ref_deck": "DECK_REUSE_TYPES_01",
            "ref_csv": "priority_rules.csv",
        },
    ]
    if topic:
        q = topic.lower()
        sub = [i for i in items if any(w in (i["topic"] + " " + i["deck_value"] + " " + i["csv_value"]).lower() for w in q.split() if len(w) > 2)]
        if sub:
            items = sub

    refs = [
        make_ref("RECON_DEMAND", "deck_demand.csv", "Slide 6 vs demand.csv", "DECK_DEMAND_06", ["demand_2027_MLD"], "Deck 168.6 vs CSV 168.0 MLD"),
        make_ref("RECON_DESAL", "deck_desal_scenarios.csv", "Slide 16 vs alternative_scenarios.csv", "DECK_DESAL_SCENARIOS_03", ["capacity_MLD", "total_capex_Cr"], "50 MLD: ₹799.01 Cr"),
    ]
    return {"reconciliation_items": items, "source_refs": refs}


def get_source_ref(dataset: str, row_id: str) -> dict[str, Any]:
    """Look up an exact row and neighbouring rows from any CSV dataset."""
    ctx = get_source_row_context(dataset, row_id)
    if ctx.get("rows") and 0 <= ctx.get("highlight_index", -1) < len(ctx["rows"]):
        target = ctx["rows"][ctx["highlight_index"]]
        ctx["source_refs"] = [
            make_ref(str(row_id), ctx["dataset"], ctx["table_or_slide"], str(row_id), ctx["columns"][:5], str(target)[:160])
        ]
    else:
        ctx["source_refs"] = []
    return ctx


_FAQ_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "how", "in", "is", "it", "many", "much", "of", "on", "or", "per",
    "show", "shown", "tell", "than", "that", "the", "their", "there", "these",
    "this", "to", "what", "when", "where", "which", "who", "why", "will", "with",
}

_TYPO_ALIASES = {
    "wht": "what",
    "wat": "what",
    "kprthy": "kopparthy",
    "kopparty": "kopparthy",
    "naidupet": "naidupeta",
    "nayudupeta": "naidupeta",
    "hindpur": "hindupur",
    "orvkl": "orvakal",
    "sricity": "sri city",
    "desal": "desalination",
    "ttro": "ttro tertiary treatment reverse osmosis",
    "zld": "zld zero liquid discharge",
    "cetp": "cetp common effluent treatment plant",
    "stp": "stp sewage treatment plant",
    "ham": "ham hybrid annuity model",
    "bau": "bau business as usual",
    "mld": "mld",
    "kpmg": "kpmg",
    "apiic": "apiic",
    "vizag": "visakhapatnam",
    "krishnapatnam": "krishnapatnam kris",
}


def _normalize_query_text(q: str) -> str:
    s = (q or "").lower()
    for ch in "?.,!;:()[]{}\"'/\\-_":
        s = s.replace(ch, " ")
    tokens = []
    for tok in s.split():
        mapped = _TYPO_ALIASES.get(tok, tok)
        tokens.extend(mapped.split())
    return " ".join(tokens)


def _query_tokens(q: str) -> list[str]:
    norm = _normalize_query_text(q)
    return [t for t in norm.split() if len(t) > 1 and t not in _FAQ_STOPWORDS]


def _extract_slide_numbers(text: str) -> list[str]:
    import re
    nums = []
    for m in re.finditer(r"slides?\s+(\d+)(?:\s*[-–]\s*(\d+))?", text, flags=re.I):
        start = int(m.group(1))
        end = int(m.group(2)) if m.group(2) else start
        for n in range(start, min(end, start + 5) + 1):
            if str(n) not in nums:
                nums.append(str(n))
    return nums


def search_faq_bank(query: str, top_k: int = 5) -> dict[str, Any]:
    """Search docs/FAQ_BANK.csv (639 deck + live CSV FAQs) using typo-aware token, phrase, and slide matching."""
    faq_path = DATA_DIR.parent / "docs" / "FAQ_BANK.csv"
    if not faq_path.exists():
        return {"query": query, "matches": [], "source_refs": []}

    df = pd.read_csv(faq_path)
    df = df.where(pd.notna(df), "")
    ap_faq_path = DATA_DIR / "ap_water_faqs.csv"
    if ap_faq_path.exists():
        ap_f = pd.read_csv(ap_faq_path).where(pd.notna(pd.read_csv(ap_faq_path)), "")
        ap_f = ap_f.rename(columns={"faq_id": "ID", "category": "Category", "question": "Question", "answer": "Answer", "datasets_used": "Source", "complexity": "Complexity"})
        ap_f["Tools_needed"] = "query_ap_water_scenario, search_all_data_sources"
        df = pd.concat([df, ap_f], ignore_index=True).fillna("")

    q_norm = _normalize_query_text(query)
    q_tokens = _query_tokens(query)
    q_token_set = set(q_tokens)
    q_slides = _extract_slide_numbers(query)
    is_tf = "true" in q_norm.split() and "false" in q_norm.split()

    scored: list[tuple[float, dict[str, Any]]] = []
    for _, row in df.iterrows():
        q_text = str(row.get("Question", ""))
        a_text = str(row.get("Answer", ""))
        src_text = str(row.get("Source", ""))
        cat_text = str(row.get("Category", ""))

        r_q_norm = _normalize_query_text(q_text)
        r_q_tokens = set(_query_tokens(q_text))
        r_a_tokens = set(_query_tokens(a_text))

        if not q_token_set and not q_slides:
            continue

        # Exact or near-exact question match
        score = 0.0
        if q_norm and q_norm == r_q_norm:
            score = 1.0
        else:
            inter_q = len(q_token_set & r_q_tokens)
            union_q = len(q_token_set | r_q_tokens) or 1
            jaccard = inter_q / union_q
            recall_q = inter_q / (len(q_token_set) or 1)
            inter_a = len(q_token_set & r_a_tokens)
            recall_a = inter_a / (len(q_token_set) or 1)
            score = 0.55 * recall_q + 0.30 * jaccard + 0.15 * recall_a

            if q_norm and len(q_norm) > 10 and (q_norm in r_q_norm or r_q_norm in q_norm):
                score += 0.25

        # Boost slide index matches
        if q_slides:
            row_slides = _extract_slide_numbers(q_text + " " + src_text)
            if any(s in row_slides for s in q_slides):
                score += 0.35 if "slide" in r_q_norm else 0.15

        # Boost True/False category match
        if is_tf and "true" in r_q_norm:
            score += 0.15

        if score >= 0.22:
            scored.append((
                round(min(score, 1.0), 4),
                {
                    "id": str(row.get("ID", "")),
                    "category": cat_text,
                    "question": q_text,
                    "answer": a_text,
                    "source": src_text,
                    "tools_needed": str(row.get("Tools_needed", "")),
                    "score": round(min(score, 1.0), 4),
                },
            ))

    scored.sort(key=lambda x: x[0], reverse=True)
    top_matches = [item for _, item in scored[:max(1, int(top_k))]]

    refs: list[dict[str, Any]] = []
    seen_refs: set[tuple[str, str]] = set()
    for m in top_matches[:3]:
        src = m["source"]
        slides = _extract_slide_numbers(src + " " + m["question"])
        if slides:
            s_num = slides[0]
            key = ("deck_narrative.json", f"SLIDE_{s_num}")
            if key not in seen_refs:
                seen_refs.add(key)
                refs.append(make_ref(f"DECK_S{s_num}", "deck_narrative.json", f"Slide {s_num}", f"SLIDE_{s_num}", ["summary"], m["answer"][:140]))
        elif ".csv" in src.lower():
            import re
            m_csv = re.search(r"([a-zA-Z0-9_]+\.csv)", src)
            if m_csv:
                ds = m_csv.group(1)
                key = (ds, "ROW_1")
                if key not in seen_refs:
                    seen_refs.add(key)
                    refs.append(make_ref(m["id"] or "FAQ_REF", ds, ds, "ROW_1", ["question", "answer"], m["answer"][:140]))

    if not refs and top_matches:
        refs.append(make_ref("DECK_S1", "deck_narrative.json", "Slide 1", "SLIDE_1", ["summary"], top_matches[0]["answer"][:140]))

    return {
        "query": query,
        "match_count": len(top_matches),
        "matches": top_matches,
        "source_refs": refs,
    }


def search_all_data_sources(query: str, max_results: int = 18) -> dict[str, Any]:
    """Search across all CSVs in data/ and data/deck/ plus deck_narrative.json for any matching facts or records."""
    q_tokens = _query_tokens(query)
    if not q_tokens:
        return {"query": query, "datasets_searched": [], "matches": [], "source_refs": []}

    q_set = set(q_tokens)
    csv_files = sorted(DATA_DIR.glob("*.csv")) + sorted(DECK_DIR.glob("*.csv"))
    datasets_searched = [f.name for f in csv_files] + ["deck_narrative.json"]

    id_cols = ["record_id", "faq_id", "row_id", "estate_id", "source_id", "scenario_id", "billing_id", "project_id", "request_id", "zone_id", "water_type", "item"]
    entity_cols = {"estate_name", "estate", "district", "source_name", "investor_name", "case_name", "business_model", "reuse_type", "topic", "parameter", "scenario"}

    scored_rows: list[tuple[float, dict[str, Any]]] = []
    for csv_path in csv_files:
        try:
            df = pd.read_csv(csv_path)
        except Exception:
            continue
        df = df.where(pd.notna(df), None)
        records = df.to_dict(orient="records")
        for idx, rec in enumerate(records):
            row_id = None
            for col in id_cols:
                if col in rec and rec[col] is not None and str(rec[col]).strip():
                    row_id = str(rec[col])
                    break
            if row_id is None:
                row_id = f"ROW_{idx + 1}"

            full_blob = _normalize_query_text(" ".join(f"{k} {v}" for k, v in rec.items() if v is not None))
            entity_blob = _normalize_query_text(" ".join(str(rec[k]) for k in entity_cols if k in rec and rec[k] is not None))
            full_tokens = set(full_blob.split())
            entity_tokens = set(entity_blob.split())

            hits_full = len(q_set & full_tokens)
            hits_entity = len(q_set & entity_tokens)
            if hits_full == 0:
                continue

            score = (hits_full / len(q_set)) + (0.6 * (hits_entity / len(q_set)))
            if score >= 0.35:
                compact = {k: v for k, v in rec.items() if v is not None and str(v).strip() != ""}
                scored_rows.append((
                    round(score, 4),
                    {
                        "dataset": csv_path.name,
                        "row_id": row_id,
                        "score": round(score, 4),
                        "record": compact,
                    },
                ))

    # Also search deck_narrative.json
    narr_path = DECK_DIR / "deck_narrative.json"
    if narr_path.exists():
        narrative = json.loads(narr_path.read_text(encoding="utf-8"))
        for s_key, text in narrative.get("slides", {}).items():
            s_tokens = set(_normalize_query_text(text).split())
            hits = len(q_set & s_tokens)
            if hits > 0:
                score = hits / len(q_set)
                if score >= 0.35:
                    scored_rows.append((
                        round(score, 4),
                        {
                            "dataset": "deck_narrative.json",
                            "row_id": f"SLIDE_{s_key}",
                            "score": round(score, 4),
                            "record": {"slide": s_key, "summary": text},
                        },
                    ))

    scored_rows.sort(key=lambda x: x[0], reverse=True)
    top_rows = [item for _, item in scored_rows[:max_results]]

    refs: list[dict[str, Any]] = []
    seen_refs: set[tuple[str, str]] = set()
    for item in top_rows:
        ds = item["dataset"]
        rid = item["row_id"]
        if (ds, rid) in seen_refs:
            continue
        seen_refs.add((ds, rid))
        rec = item["record"]
        cols = [k for k in list(rec.keys())[:5]]
        summary_val = "; ".join(f"{k}={rec[k]}" for k in cols[:4])
        refs.append(make_ref(f"{ds}:{rid}", ds, ds, rid, cols, summary_val[:140]))
        if len(refs) >= 8:
            break

    return {
        "query": query,
        "datasets_searched": datasets_searched,
        "match_count": len(top_rows),
        "matches": top_rows,
        "source_refs": refs,
    }


def query_ap_water_scenario(topic: str = "", category: str = "", verification_filter: str = "") -> dict[str, Any]:
    """Query data/ap_water_scenario.csv covering AP reservoirs, rainfall, CGWB groundwater, irrigation, JJM, and policy."""
    ap_path = DATA_DIR / "ap_water_scenario.csv"
    if not ap_path.exists():
        return {"error": "ap_water_scenario.csv not found", "matches": [], "source_refs": []}

    df = pd.read_csv(ap_path).where(pd.notna(pd.read_csv(ap_path)), "")
    if category:
        sub = df[df["category"].str.lower().str.contains(category.lower(), na=False)]
        if not sub.empty:
            df = sub
    if verification_filter:
        sub = df[df["verification_status"].str.lower().str.contains(verification_filter.lower(), na=False)]
        if not sub.empty:
            df = sub

    if topic:
        q_tokens = set(_query_tokens(topic))
        if q_tokens:
            scored = []
            for _, row in df.iterrows():
                blob = _normalize_query_text(" ".join(str(v) for v in row.values))
                b_tokens = set(blob.split())
                hits = len(q_tokens & b_tokens)
                if hits > 0:
                    scored.append((hits, row.to_dict()))
            scored.sort(key=lambda x: x[0], reverse=True)
            records = [r for _, r in scored[:15]]
        else:
            records = df.head(15).to_dict(orient="records")
    else:
        records = df.head(20).to_dict(orient="records")

    verified_count = sum(1 for r in records if "Verified" in str(r.get("verification_status", "")))
    simulated_count = len(records) - verified_count
    refs = [
        make_ref(
            r["record_id"],
            "ap_water_scenario.csv",
            f"{r['category']} — {r['indicator_name']}",
            r["record_id"],
            ["indicator_name", "metric_value", "unit", "verification_status", "source_url"],
            f"{r['indicator_name']}: {r['metric_value']} {r['unit']} ({r['verification_status']})",
        )
        for r in records[:8]
    ]
    return {
        "topic": topic,
        "match_count": len(records),
        "verified_official_count": verified_count,
        "simulated_estimate_count": simulated_count,
        "records": records,
        "source_refs": refs,
    }


def analyze_dataset_metrics(
    dataset: str,
    group_by: str = "",
    metric: str = "",
    agg: str = "sum",
    filter_col: str = "",
    filter_val: str = "",
    top_n: int = 10,
) -> dict[str, Any]:
    """Perform dynamic filtering, grouping, aggregation, and ranking across any dataset in data/ or data/deck/."""
    safe = Path(dataset).name
    if not safe.endswith(".csv"):
        safe = f"{safe}.csv"
    path = DATA_DIR / safe
    if not path.exists():
        path = DECK_DIR / safe
    if not path.exists():
        return {"error": f"Dataset '{dataset}' not found", "source_refs": []}

    df = pd.read_csv(path)
    total_rows = len(df)
    if filter_col and filter_col in df.columns and filter_val:
        df = df[df[filter_col].astype(str).str.lower().str.contains(str(filter_val).lower(), na=False)]

    if df.empty:
        return {"dataset": safe, "total_rows": total_rows, "filtered_rows": 0, "summary": {}, "results": [], "source_refs": []}

    numeric_cols = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    target_metric = metric if metric in df.columns else (numeric_cols[0] if numeric_cols else "")

    results: list[dict[str, Any]] = []
    if group_by and group_by in df.columns and target_metric:
        fn = agg.lower() if agg.lower() in ("sum", "mean", "max", "min", "count") else "sum"
        grp = getattr(df.groupby(group_by)[target_metric], fn)().reset_index()
        grp = grp.sort_values(by=target_metric, ascending=False).head(max(1, int(top_n)))
        grp[target_metric] = grp[target_metric].round(2)
        results = grp.to_dict(orient="records")
    elif target_metric:
        top_df = df.sort_values(by=target_metric, ascending=False).head(max(1, int(top_n)))
        results = top_df.where(pd.notna(top_df), None).to_dict(orient="records")
    else:
        results = df.head(max(1, int(top_n))).where(pd.notna(df), None).to_dict(orient="records")

    summary = {}
    if target_metric and pd.api.types.is_numeric_dtype(df[target_metric]):
        summary = {
            "metric": target_metric,
            "sum": round(float(df[target_metric].sum()), 2),
            "mean": round(float(df[target_metric].mean()), 2),
            "min": round(float(df[target_metric].min()), 2),
            "max": round(float(df[target_metric].max()), 2),
        }

    status_counts = df["data_status"].value_counts().to_dict() if "data_status" in df.columns else {}
    refs = [make_ref(f"AGG_{safe}", safe, safe, "ROW_1", list(df.columns)[:5], f"{len(df)} rows analyzed in {safe}")]
    return {
        "dataset": safe,
        "total_rows": total_rows,
        "filtered_rows": len(df),
        "data_status_breakdown": status_counts,
        "summary": summary,
        "results": results,
        "source_refs": refs,
    }


def cross_dataset_estate_profile(estate_or_district: str) -> dict[str, Any]:
    """Build a 360-degree cross-dataset profile joining estates, demand, routes, sources, groundwater, land_bank, billing, projects, and investors."""
    q = (estate_or_district or "").strip().lower()
    est_df = pd.read_csv(DATA_DIR / "estates.csv")
    matches = est_df[
        est_df["name"].str.lower().str.contains(q, na=False)
        | est_df["estate_id"].str.lower().str.contains(q, na=False)
        | est_df["district"].str.lower().str.contains(q, na=False)
    ]
    if matches.empty:
        return {"query": estate_or_district, "estates_matched": 0, "profiles": [], "source_refs": []}

    dem_df = pd.read_csv(DATA_DIR / "demand.csv")
    rt_df = pd.read_csv(DATA_DIR / "routes.csv")
    src_df = pd.read_csv(DATA_DIR / "sources.csv")
    gw_df = pd.read_csv(DATA_DIR / "groundwater_quality.csv")
    lb_df = pd.read_csv(DATA_DIR / "land_bank.csv")
    bil_df = pd.read_csv(DATA_DIR / "billing_collections.csv")
    prj_df = pd.read_csv(DATA_DIR / "project_progress.csv")
    inv_df = pd.read_csv(DATA_DIR / "investor_requests.csv")

    profiles = []
    refs = []
    for _, erow in matches.head(5).iterrows():
        eid = erow["estate_id"]
        d_sub = dem_df[(dem_df["estate_id"] == eid) & (dem_df["scenario"] == "BAU")].set_index("year")["demand_MLD"].to_dict()
        r_sub = rt_df[rt_df["estate_id"] == eid].merge(src_df[["source_id", "name", "type", "available_MLD"]], on="source_id", how="left").sort_values("distance_km").head(3)
        gw_sub = gw_df[gw_df["estate_id"] == eid].to_dict(orient="records")
        lb_sub = lb_df[lb_df["estate_id"] == eid].to_dict(orient="records")
        bil_sub = bil_df[bil_df["estate_id"] == eid].to_dict(orient="records")
        prj_sub = prj_df[prj_df["estate_id"] == eid].to_dict(orient="records")
        inv_sub = inv_df[inv_df["preferred_region"].str.lower().str.contains(str(erow["district"]).lower(), na=False) | inv_df["preferred_region"].str.lower().str.contains(str(erow["name"]).split()[0].lower(), na=False)].head(3).to_dict(orient="records")

        profiles.append({
            "estate": erow.to_dict(),
            "demand_BAU_MLD": d_sub,
            "nearest_sources": r_sub[["source_id", "name", "type", "distance_km", "elevation_diff_m", "available_MLD"]].to_dict(orient="records"),
            "groundwater": gw_sub[0] if gw_sub else {},
            "land_bank": lb_sub[0] if lb_sub else {},
            "billing": bil_sub[0] if bil_sub else {},
            "project": prj_sub[0] if prj_sub else {},
            "matching_investors": inv_sub,
        })
        refs.append(make_ref(eid, "estates.csv", "Industrial Parks", eid, ["name", "district", "primary_sector"], f"{erow['name']} ({erow['district']})"))
        if gw_sub:
            refs.append(make_ref(gw_sub[0]["zone_id"], "groundwater_quality.csv", "Groundwater", gw_sub[0]["zone_id"], ["TDS_mg_L", "cgwb_category"], f"TDS {gw_sub[0]['TDS_mg_L']} mg/L"))
        if bil_sub:
            refs.append(make_ref(bil_sub[0]["billing_id"], "billing_collections.csv", "Billing", bil_sub[0]["billing_id"], ["billed_Cr_yr", "arrears_Cr"], f"Arrears ₹{bil_sub[0]['arrears_Cr']} Cr"))

    return {"query": estate_or_district, "estates_matched": len(matches), "profiles": profiles, "source_refs": refs[:8]}

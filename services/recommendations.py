"""
Executive Question Recommendation Engine for Senior APIIC Officials.
Surfaces business-driven questions strictly backed by present dataset context,
using 'districts' terminology consistently and zero technical jargon.
"""

from pathlib import Path
import re
from typing import Any
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
DOCS_DIR = ROOT_DIR / "docs"

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
    "from", "how", "in", "is", "it", "of", "on", "or", "the", "to", "what",
    "when", "where", "which", "who", "why", "will", "with",
}

_IMMERSION_BLOCKLIST = (
    "slide", "slides", "csv", "deck", "json", "faq", "agent", "dataset",
    "row", "column", "tool", "true or false", "not in", "kpmg", "tejas",
    "abhinav", "nicsi", "what does", "stand for", "360-degree", "cross-dataset",
)

_NO_DATA_PHRASES = (
    "does not specify", "not available in the deck", "not in the deck",
    "information not available", "not provided", "no data",
)

_CACHE: dict[str, Any] = {}


def _is_valid_backed_question(q: str, ans: str) -> bool:
    ql = q.lower()
    al = ans.lower()
    if any(bad in ql for bad in _IMMERSION_BLOCKLIST):
        return False
    if any(nodata in al for nodata in _NO_DATA_PHRASES):
        return False
    if len(q.strip()) < 22 or len(ans.strip()) < 20:
        return False
    return True


def _normalize_districts(q: str) -> str:
    s = re.sub(r"\bindustrial parks\b", "districts", q, flags=re.I)
    s = re.sub(r"\bindustrial park\b", "district", s, flags=re.I)
    s = re.sub(r"\bestates\b", "districts", s, flags=re.I)
    s = re.sub(r"\bestate\b", "district", s, flags=re.I)
    return s


def _load_rec_data() -> dict[str, Any]:
    if _CACHE:
        return _CACHE
    est = pd.read_csv(DATA_DIR / "estates.csv")
    dem = pd.read_csv(DATA_DIR / "demand.csv")
    active_eids = set(dem["estate_id"].unique())
    est = est[est["estate_id"].isin(active_eids)].copy()

    ap_faq = pd.read_csv(DATA_DIR / "ap_water_faqs.csv").where(pd.notna(pd.read_csv(DATA_DIR / "ap_water_faqs.csv")), "")
    faq_bank = pd.DataFrame()
    fb_path = DOCS_DIR / "FAQ_BANK.csv"
    if fb_path.exists():
        faq_bank = pd.read_csv(fb_path).where(pd.notna(pd.read_csv(fb_path)), "")

    faq_pool: list[dict[str, str]] = []
    for _, r in ap_faq.iterrows():
        q_txt = _normalize_districts(str(r.get("question", "")).strip())
        a_txt = str(r.get("answer", "")).strip()
        if _is_valid_backed_question(q_txt, a_txt):
            faq_pool.append({
                "question": q_txt,
                "answer": a_txt,
                "category": str(r.get("category", "Strategy")).strip(),
                "complexity": str(r.get("complexity", "Moderate")).strip() or "Moderate",
                "source_pool": "exec",
            })
    for _, r in faq_bank.iterrows():
        q_txt = _normalize_districts(str(r.get("Question", "")).strip())
        a_txt = str(r.get("Answer", "")).strip()
        comp = str(r.get("Complexity", "Basic")).strip()
        if comp.lower() in ("basic",) and not any(k in q_txt.lower() for k in ("viable", "payback", "capex", "opex", "revenue", "strategy", "risk", "deficit", "ham", "bot", "tariff")):
            continue
        if _is_valid_backed_question(q_txt, a_txt):
            faq_pool.append({
                "question": q_txt,
                "answer": a_txt,
                "category": str(r.get("Category", "Strategy")).strip(),
                "complexity": comp or "Moderate",
                "source_pool": "bank",
            })

    _CACHE.update({"estates": est, "faq_pool": faq_pool})
    return _CACHE


def get_dynamic_recommendations(query: str, mode: str = "ai", limit: int = 6) -> dict[str, Any]:
    data = _load_rec_data()
    q = (query or "").strip()
    ql = q.lower()
    is_ai = mode.lower() in ("ai", "true", "1", "on")

    raw_tokens = [t for t in re.sub(r"[^a-z0-9\s]", " ", ql).split() if len(t) >= 2]
    tokens = [t for t in raw_tokens if t not in _STOPWORDS] or raw_tokens

    scored: list[tuple[float, dict[str, str]]] = []
    if tokens:
        for item in data["faq_pool"]:
            q_low = item["question"].lower()
            a_low = item["answer"].lower()
            c_low = item["category"].lower()

            q_hits = sum(1 for t in tokens if re.search(r"\b" + re.escape(t), q_low))
            a_hits = sum(1 for t in tokens if re.search(r"\b" + re.escape(t), a_low))
            c_hits = sum(1 for t in tokens if re.search(r"\b" + re.escape(t), c_low))
            if q_hits == 0 and a_hits == 0 and c_hits == 0:
                continue

            score = (q_hits * 3.0) + (c_hits * 1.2) + (a_hits * 0.6)
            if len(ql) >= 3 and ql in q_low:
                score += 4.0
            if item["source_pool"] == "exec":
                score += 2.5
            comp_low = item["complexity"].lower()
            if comp_low in ("complex", "moderate", "advanced"):
                score += 1.0

            scored.append((score, item))

    scored.sort(key=lambda x: x[0], reverse=True)

    recs: list[dict[str, str]] = []
    seen: set[str] = set()

    def _add(question: str, complexity: str, category: str):
        if any(bad in question.lower() for bad in _IMMERSION_BLOCKLIST):
            return
        k = question.strip().lower()
        if k not in seen and len(recs) < limit:
            seen.add(k)
            recs.append({
                "question": question.strip(),
                "complexity": complexity,
                "category": category,
            })

    # District-backed dynamic suggestions only when district data is verified present
    if len(ql) >= 4:
        for _, r in data["estates"].iterrows():
            dist = str(r["district"])
            if ql in dist.lower() or any(t in dist.lower() for t in tokens if len(t) >= 5):
                _add(f"What is the 2027 BAU water deficit, required CAPEX, and mitigation plan for {dist} district?", "Moderate", "District Planning")
                _add(f"Which locations in {dist} district have available land and water for new investors?", "Moderate", "Investor Facilitation")
                break

    for _, item in scored:
        _add(item["question"], item["complexity"], item["category"])
        if len(recs) >= limit:
            break

    return {
        "query": query,
        "mode": "ai" if is_ai else "non_ai",
        "detected_topic": recs[0]["category"] if recs else "Executive Strategy",
        "recommendations": recs[:limit],
    }

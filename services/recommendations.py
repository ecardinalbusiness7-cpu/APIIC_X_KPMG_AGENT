"""
Executive Question Recommendation Engine for Senior APIIC Officials.
Surfaces business-driven, strategy, financial viability, and risk-mitigation questions
from curated executive FAQs without exposing internal files, slides, or technical jargon.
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

_CACHE: dict[str, Any] = {}


def _is_executive_question(q: str) -> bool:
    ql = q.lower()
    if any(bad in ql for bad in _IMMERSION_BLOCKLIST):
        return False
    if len(q.strip()) < 22:
        return False
    return True


def _load_rec_data() -> dict[str, Any]:
    if _CACHE:
        return _CACHE
    est = pd.read_csv(DATA_DIR / "estates.csv")
    ap_faq = pd.read_csv(DATA_DIR / "ap_water_faqs.csv").where(pd.notna(pd.read_csv(DATA_DIR / "ap_water_faqs.csv")), "")
    faq_bank = pd.DataFrame()
    fb_path = DOCS_DIR / "FAQ_BANK.csv"
    if fb_path.exists():
        faq_bank = pd.read_csv(fb_path).where(pd.notna(pd.read_csv(fb_path)), "")

    faq_pool: list[dict[str, str]] = []
    for _, r in ap_faq.iterrows():
        q_txt = str(r.get("question", "")).strip()
        if _is_executive_question(q_txt):
            faq_pool.append({
                "question": q_txt,
                "answer": str(r.get("answer", "")).strip(),
                "category": str(r.get("category", "Strategy")).strip(),
                "complexity": str(r.get("complexity", "Moderate")).strip() or "Moderate",
                "source_pool": "exec",
            })
    for _, r in faq_bank.iterrows():
        q_txt = str(r.get("Question", "")).strip()
        comp = str(r.get("Complexity", "Basic")).strip()
        # Keep only business/analytical questions from FAQ_BANK (skip basic/trivial lookups)
        if comp.lower() in ("basic",) and not any(k in q_txt.lower() for k in ("viable", "payback", "capex", "opex", "revenue", "strategy", "risk", "deficit", "ham", "bot", "tariff")):
            continue
        if _is_executive_question(q_txt):
            faq_pool.append({
                "question": q_txt,
                "answer": str(r.get("Answer", "")).strip(),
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
        if not _is_executive_question(question):
            return
        k = question.strip().lower()
        if k not in seen and len(recs) < limit:
            seen.add(k)
            recs.append({
                "question": question.strip(),
                "complexity": complexity,
                "category": category,
            })

    # Add business-driven estate/district strategic questions if an estate or district is typed
    if len(ql) >= 4:
        for _, r in data["estates"].iterrows():
            ename = str(r["name"])
            dist = str(r["district"])
            if ql in ename.lower() or any(t in ename.lower() for t in tokens if len(t) >= 4):
                _add(f"What water augmentation and expansion strategy is most viable for {ename} through 2040?", "Complex", "Expansion Strategy")
                _add(f"How do supply constraints, groundwater quality, and billing arrears affect investor readiness in {ename}?", "Moderate", "Risk & Readiness")
                break
            if ql in dist.lower() or any(t in dist.lower() for t in tokens if len(t) >= 5):
                _add(f"Which industrial parks in {dist} district can accommodate new water-intensive investors?", "Moderate", "Investor Facilitation")
                _add(f"What is the 2027 BAU water deficit and mitigation plan for {dist} district?", "Moderate", "Mitigation Strategy")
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

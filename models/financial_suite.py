"""Unified entry point, chaining engine, and intent-based selector for FM-001 to FM-100."""

from __future__ import annotations

import re
from typing import Any

from models import fm_core
from models import fm_batch1_ab  # noqa: F401
from models import fm_batch2_cd  # noqa: F401
from models import fm_batch3_ef  # noqa: F401
from models import fm_batch4_ghi  # noqa: F401

FINANCIAL_MODELS_REGISTRY = fm_core.FINANCIAL_MODELS_REGISTRY


def _normalize_model_id(model_id: str) -> str:
    raw = str(model_id or "").strip().upper()
    m = re.match(r"^FM[-_]?(\d{1,3})$", raw)
    if m:
        return f"FM-{int(m.group(1)):03d}"
    return raw


def list_financial_models(
    category: str | None = None,
    level: str | None = None,
    pillar: str | None = None,
) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for fid in sorted(FINANCIAL_MODELS_REGISTRY.keys()):
        meta = FINANCIAL_MODELS_REGISTRY[fid]
        if category and meta["category"].lower() != category.lower():
            continue
        if level and meta["level"].lower() != level.lower():
            continue
        if pillar and pillar not in meta["pillars"]:
            continue
        items.append({
            "id": meta["id"],
            "name": meta["name"],
            "category": meta["category"],
            "level": meta["level"],
            "pillars": list(meta["pillars"]),
            "model_type": meta["model_type"],
            "required_inputs": list(meta["required_inputs"]),
            "outputs": list(meta["outputs"]),
            "default_assumptions": list(meta["default_assumptions"]),
        })
    return items


def run_financial_model(model_id: str, inputs: dict[str, Any] | None = None) -> dict[str, Any]:
    norm_id = _normalize_model_id(model_id)
    meta = FINANCIAL_MODELS_REGISTRY.get(norm_id)
    if not meta:
        return {
            "model_id": norm_id,
            "status": "not_found",
            "message": f"Financial model '{model_id}' is not registered.",
        }
    defaults, status_tag = fm_core.get_defaults()
    inp = dict(inputs or {})
    res = meta["func"](inp, defaults, status_tag)
    res["model_id"] = meta["id"]
    res["name"] = meta["name"]
    res["category"] = meta["category"]
    res["level"] = meta["level"]
    res["pillars"] = list(meta["pillars"])
    res["model_type"] = meta["model_type"]
    res["method"] = meta["method"]
    res["inputs_used"] = {k: inp[k] for k in meta["required_inputs"] if k in inp}
    return res


def _summarize_model_output(res: dict[str, Any]) -> str:
    if res.get("status") != "ok":
        return str(res.get("message") or "Not available")
    skip = {
        "model_id", "name", "category", "level", "pillars", "model_type",
        "method", "status", "assumptions_used", "inputs_used", "schedule",
        "yearly_cashflows", "yearly_details", "simulations_summary",
    }
    parts: list[str] = []
    for k, v in res.items():
        if k in skip or isinstance(v, (list, dict)):
            continue
        parts.append(f"{k}={v}")
        if len(parts) >= 4:
            break
    return ", ".join(parts) if parts else "Calculated"


def run_financial_chain(
    steps: list[str | dict[str, Any]],
    initial_inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run a sequence of financial models, passing upstream outputs into downstream inputs."""
    ctx: dict[str, Any] = dict(initial_inputs or {})
    steps_results: list[dict[str, Any]] = []
    executed_models: list[dict[str, Any]] = []
    chain_sequence: list[str] = []
    all_assumptions: dict[str, str] = {}
    prev_meta_name: str | None = None

    for step in steps:
        if isinstance(step, str):
            mid = _normalize_model_id(step)
            step_inputs: dict[str, Any] = {}
            map_outputs: dict[str, str] = {}
        else:
            mid = _normalize_model_id(step.get("model_id", ""))
            step_inputs = dict(step.get("inputs") or {})
            map_outputs = dict(step.get("map_outputs") or {})

        merged_inputs = {**ctx, **step_inputs}
        res = run_financial_model(mid, merged_inputs)
        steps_results.append(res)

        if res.get("status") == "ok":
            # Propagate outputs into shared context
            for k, v in res.items():
                if k not in ("model_id", "name", "category", "level", "pillars", "model_type", "method", "status", "assumptions_used", "inputs_used"):
                    ctx[k] = v
            # Common cross-model aliases
            if "estimated_capex_cr" in res:
                ctx["capex_cr"] = res["estimated_capex_cr"]
            if "scaled_capex_cr" in res:
                ctx["capex_cr"] = res["scaled_capex_cr"]
            if "annual_debt_service_cr" in res:
                ctx["debt_service_cr"] = res["annual_debt_service_cr"]
            if "annual_ebitda_cr" in res:
                ctx["ebitda_cr"] = res["annual_ebitda_cr"]
            for src_k, dst_k in map_outputs.items():
                if src_k in res:
                    ctx[dst_k] = res[src_k]

            for ak, av in (res.get("assumptions_used") or {}).items():
                all_assumptions[f"{mid}.{ak}"] = av

            executed_models.append({
                "id": res["model_id"],
                "name": res["name"],
                "type": res["model_type"],
                "pillars": res["pillars"],
                "inputs": res.get("inputs_used", {}),
                "assumptions": res.get("assumptions_used", {}),
                "output_summary": _summarize_model_output(res),
                "result": res,
            })
            if prev_meta_name:
                chain_sequence.append(f"{prev_meta_name} feeds {res['model_id']} {res['name']}")
            prev_meta_name = f"{res['model_id']} {res['name']}"

    all_ok = bool(steps_results) and all(r.get("status") == "ok" for r in steps_results)
    return {
        "status": "ok" if all_ok else ("partial" if executed_models else "missing_inputs"),
        "steps_results": steps_results,
        "executed_models": executed_models,
        "chain_sequence": chain_sequence,
        "final_outputs": ctx,
        "assumptions_used": all_assumptions,
    }


_INTENT_RULES: list[tuple[tuple[str, ...], str]] = [
    (("npv", "net present value", "worth building", "viable", "viability", "return"), "FM-016"),
    (("irr", "internal rate of return", "return"), "FM-017"),
    (("mirr", "modified irr"), "FM-018"),
    (("discounted payback", "payback"), "FM-019"),
    (("simple payback",), "FM-015"),
    (("dscr", "debt service coverage"), "FM-043"),
    (("loan", "amortisation", "amortization", "emi", "debt schedule"), "FM-044"),
    (("wacc", "cost of capital"), "FM-097"),
    (("tariff fall", "tariff drop", "tariff change", "tariff sensitivity", "price fall"), "FM-075"),
    (("break-even", "breakeven", "break even"), "FM-007"),
    (("depreciation",), "FM-009"),
    (("unit cost", "cost per kl"), "FM-001"),
    (("monte carlo", "stochastic", "simulation"), "FM-068"),
    (("economies of scale", "scale up", "scaling"), "FM-085"),
    (("real option", "defer", "delay"), "FM-096"),
    (("carbon", "esg", "green"), "FM-095"),
    (("ham", "hybrid annuity"), "FM-088"),
    (("vijayawada", "sri city", "capex"), "FM-085"),
]


def select_financial_models(
    question: str,
    available_inputs: dict[str, Any] | None = None,
) -> list[str]:
    """Select only fitting FM-xxx models by intent; return [] if none fit."""
    q = str(question or "").lower()
    selected: list[str] = []
    for keywords, mid in _INTENT_RULES:
        if any(kw in q for kw in keywords):
            if mid not in selected:
                selected.append(mid)
    # Also match explicit FM-xxx IDs in the question
    for m in re.finditer(r"\bfm[-_]?(\d{1,3})\b", q):
        mid = f"FM-{int(m.group(1)):03d}"
        if mid in FINANCIAL_MODELS_REGISTRY and mid not in selected:
            selected.append(mid)
    return selected

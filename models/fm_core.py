"""Core helpers and registry container for the 100 APIIC Financial Models (FM-001 to FM-100)."""

from __future__ import annotations

import math
from typing import Any, Callable
from models.config_loader import load_financial_defaults

FINANCIAL_MODELS_REGISTRY: dict[str, dict[str, Any]] = {}


def get_defaults() -> tuple[dict[str, Any], str]:
    cfg = load_financial_defaults()
    return dict(cfg.get("rates") or {}), str(cfg.get("status", "to be validated by APIIC"))


def check_required(inputs: dict[str, Any], required: list[str]) -> list[str]:
    missing = []
    for k in required:
        val = inputs.get(k)
        if val is None or val == "":
            missing.append(k)
    return missing


def missing_response(model_id: str, missing: list[str]) -> dict[str, Any]:
    return {
        "model_id": model_id,
        "status": "missing_inputs",
        "missing_inputs": missing,
        "message": f"Not available — missing required input(s): {', '.join(missing)}.",
        "assumptions_used": {},
    }


def assumptions_note(keys: list[str], defaults: dict[str, Any], inputs: dict[str, Any], status_tag: str) -> dict[str, str]:
    used: dict[str, str] = {}
    for k in keys:
        if k in inputs and inputs[k] is not None:
            used[k] = f"{inputs[k]} (user/dataset input)"
        elif k in defaults:
            used[k] = f"{defaults[k]} (default — {status_tag})"
    return used


def safe_div(num: float, den: float, default: float | None = None) -> float | None:
    if den == 0 or math.isnan(den) or math.isinf(den):
        return default
    return num / den


def npv_calc(rate: float, cashflows: list[float]) -> float:
    return sum(cf / ((1.0 + rate) ** t) for t, cf in enumerate(cashflows))


def irr_calc(cashflows: list[float]) -> float | None:
    """Deterministic bisection IRR for arbitrary cash flow series with at least one sign change."""
    if not cashflows or len(cashflows) < 2:
        return None
    has_pos = any(c > 0 for c in cashflows)
    has_neg = any(c < 0 for c in cashflows)
    if not (has_pos and has_neg):
        return None
    low, high = -0.95, 5.0
    f_low = npv_calc(low, cashflows)
    f_high = npv_calc(high, cashflows)
    if f_low * f_high > 0:
        # Try wider upper bound
        high = 20.0
        f_high = npv_calc(high, cashflows)
        if f_low * f_high > 0:
            return None
    for _ in range(120):
        mid = (low + high) / 2.0
        f_mid = npv_calc(mid, cashflows)
        if abs(f_mid) < 1e-9 or (high - low) < 1e-9:
            return mid
        if f_low * f_mid <= 0:
            high = mid
            f_high = f_mid
        else:
            low = mid
            f_low = f_mid
    return (low + high) / 2.0


def register_model(
    model_id: str,
    name: str,
    category: str,
    level: str,
    pillars: list[str],
    model_type: str,
    required_inputs: list[str],
    method: str,
    outputs: list[str],
    default_assumptions: list[str],
) -> Callable[[Callable[[dict[str, Any], dict[str, Any], str], dict[str, Any]]], Callable]:
    def decorator(fn: Callable[[dict[str, Any], dict[str, Any], str], dict[str, Any]]) -> Callable:
        FINANCIAL_MODELS_REGISTRY[model_id] = {
            "id": model_id,
            "name": name,
            "category": category,
            "level": level,
            "pillars": pillars,
            "model_type": model_type,
            "required_inputs": required_inputs,
            "method": method,
            "outputs": outputs,
            "default_assumptions": default_assumptions,
            "func": fn,
        }
        return fn
    return decorator

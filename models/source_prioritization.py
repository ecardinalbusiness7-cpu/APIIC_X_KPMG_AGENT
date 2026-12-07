"""
Model 8: Source Prioritization and Selection Model (M8_SOURCE_PRIORITIZATION)
Sorts available sources by approved priority order (reservoir/canal -> seawater -> STP -> municipal)
and distance, filling demand from highest-priority sources up to available quantity while
respecting existing allocations across estates.
"""

from typing import Any
import pandas as pd
from models.source_availability import assess_source_availability
from models.gis_distance import compute_distance_and_factor


def prioritize_and_select_sources(
    estate_id: str,
    estate_demand_mld: float,
    sources_df: pd.DataFrame,
    routes_df: pd.DataFrame,
    estates_df: pd.DataFrame,
    priority_df: pd.DataFrame,
    remaining_source_pool: dict[str, float] | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Select an optimal source mix for a single estate respecting priority & remaining pool."""
    prio_map = {str(r["source_type"]): int(r["rank"]) for _, r in priority_df.iterrows()}

    estate_row = estates_df[estates_df["estate_id"] == estate_id]
    if estate_row.empty:
        raise ValueError(f"Unknown estate_id={estate_id}")
    elat = estate_row.iloc[0]["lat"]
    elon = estate_row.iloc[0]["lon"]

    # Build candidate routes for this estate
    candidates = []
    estate_routes = routes_df[routes_df["estate_id"] == estate_id]

    for _, r in estate_routes.iterrows():
        sid = str(r["source_id"])
        src_match = sources_df[sources_df["source_id"] == sid]
        if src_match.empty:
            continue
        src = src_match.iloc[0]

        # Respect shared pool if provided, else use source's available_MLD
        pool_avail = (
            float(remaining_source_pool.get(sid, 0.0))
            if remaining_source_pool is not None
            else float(src["available_MLD"])
        )
        if pool_avail <= 0.0:
            continue

        # Compute distance (with haversine fallback)
        try:
            dist_res = compute_distance_and_factor(
                distance_km=r["distance_km"] if pd.notna(r["distance_km"]) else None,
                source_lat=src["lat"] if pd.notna(src["lat"]) else None,
                source_lon=src["lon"] if pd.notna(src["lon"]) else None,
                estate_lat=elat if pd.notna(elat) else None,
                estate_lon=elon if pd.notna(elon) else None,
                params=params,
            )
        except ValueError:
            continue

        stype = str(src["type"])
        prio_rank = prio_map.get(stype, int(src.get("priority", 99)))
        is_existing = str(r.get("existing_infra", "N")).strip().upper() == "Y"

        # Prefer priority rank, then existing infrastructure, then shorter distance
        candidates.append(
            {
                "source_id": sid,
                "source_name": str(src["name"]),
                "source_type": stype,
                "priority_rank": prio_rank,
                "existing_infra": is_existing,
                "existing_capacity_MLD": float(r.get("existing_capacity_MLD", 0.0) or 0.0),
                "distance_km": dist_res["distance_km"],
                "distance_estimated": dist_res["estimated"],
                "distance_factor": dist_res["distance_factor"],
                "elevation_diff_m": float(r.get("elevation_diff_m", 0.0) or 0.0),
                "base_opex_cr_per_mld": float(r.get("base_opex_cr_per_mld", 0.75) or 0.75),
                "pool_available_MLD": pool_avail,
            }
        )

    # Sort by: priority_rank ASC, existing_infra DESC, distance_km ASC
    candidates.sort(key=lambda c: (c["priority_rank"], not c["existing_infra"], c["distance_km"]))

    remaining_demand = float(estate_demand_mld)
    allocations = []

    for c in candidates:
        if remaining_demand <= 1e-6:
            break

        # If existing infra has a dedicated capacity cap and it's > 0, respect pool;
        # otherwise use pool_available_MLD.
        avail_for_route = c["pool_available_MLD"]
        if c["existing_infra"] and c["existing_capacity_MLD"] > 0:
            avail_for_route = min(avail_for_route, c["existing_capacity_MLD"])

        if avail_for_route <= 1e-6:
            continue

        avail_res = assess_source_availability(
            available_mld=avail_for_route,
            estate_demand_mld=remaining_demand,
            source_id=c["source_id"],
            estate_id=estate_id,
        )
        take_mld = avail_res["supplied_MLD"]
        if take_mld <= 0:
            continue

        if remaining_source_pool is not None:
            remaining_source_pool[c["source_id"]] = round(max(0.0, remaining_source_pool[c["source_id"]] - take_mld), 4)

        remaining_demand = round(max(0.0, remaining_demand - take_mld), 4)
        share_of_total_pct = round((take_mld / estate_demand_mld) * 100.0, 1) if estate_demand_mld > 0 else 0.0

        allocations.append(
            {
                "source_id": c["source_id"],
                "source_name": c["source_name"],
                "source_type": c["source_type"],
                "priority_rank": c["priority_rank"],
                "supplied_MLD": round(take_mld, 2),
                "share_pct": share_of_total_pct,
                "distance_km": c["distance_km"],
                "distance_estimated": c["distance_estimated"],
                "distance_factor": c["distance_factor"],
                "elevation_diff_m": c["elevation_diff_m"],
                "existing_infra": "Y" if c["existing_infra"] else "N",
                "base_opex_cr_per_mld": c["base_opex_cr_per_mld"],
            }
        )

    return {
        "model_id": "M8_SOURCE_PRIORITIZATION",
        "estate_id": estate_id,
        "estate_demand_MLD": round(float(estate_demand_mld), 2),
        "total_supplied_MLD": round(sum(a["supplied_MLD"] for a in allocations), 2),
        "unmet_gap_MLD": round(remaining_demand, 2),
        "allocations": allocations,
    }

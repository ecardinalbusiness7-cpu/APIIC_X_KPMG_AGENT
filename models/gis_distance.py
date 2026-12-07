"""
Model 3: GIS and Distance Optimization Model (M3_GIS_DISTANCE)
Computes conveyance distance (with haversine fallback if distance_km is missing)
and assigns the OPEX distance factor from config/parameters.yaml.
"""

import math
from typing import Any
from models.config_loader import load_parameters


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km between two WGS84 coordinates."""
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return round(2.0 * r * math.asin(math.sqrt(a)), 2)


def compute_distance_and_factor(
    distance_km: float | None = None,
    source_lat: float | None = None,
    source_lon: float | None = None,
    estate_lat: float | None = None,
    estate_lon: float | None = None,
    params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return distance_km, whether it was estimated via haversine, and OPEX distance_factor."""
    cfg = params or load_parameters()
    estimated = False

    if distance_km is not None and not (isinstance(distance_km, float) and math.isnan(distance_km)):
        dist = float(distance_km)
    else:
        if None in (source_lat, source_lon, estate_lat, estate_lon) or any(
            isinstance(v, float) and math.isnan(v) for v in (source_lat, source_lon, estate_lat, estate_lon)
        ):
            raise ValueError("Cannot compute distance: distance_km and coordinates are missing.")
        dist = haversine_km(float(source_lat), float(source_lon), float(estate_lat), float(estate_lon))
        estimated = True

    factor = cfg["opex"]["distance_factors"][-1]["factor"]
    for bracket in cfg["opex"]["distance_factors"]:
        if dist <= float(bracket["max_km"]):
            factor = float(bracket["factor"])
            break

    return {
        "model_id": "M3_GIS_DISTANCE",
        "distance_km": round(dist, 2),
        "estimated": estimated,
        "distance_factor": factor,
        "formula": f"distance={round(dist, 2)} km ({'haversine estimated' if estimated else 'route table'}) -> distance_factor={factor}",
    }

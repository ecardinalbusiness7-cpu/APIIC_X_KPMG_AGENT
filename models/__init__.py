"""
APIIC Standard Model Library (deterministic, versioned, reusable across services).
"""

from models.config_loader import load_parameters, load_weights, load_agents_registry
from models.demand_forecasting import forecast_demand
from models.source_availability import assess_source_availability
from models.gis_distance import compute_distance_and_factor, haversine_km
from models.elevation_energy import compute_elevation_factor
from models.infrastructure_capex import compute_capex
from models.operating_cost import compute_opex
from models.revenue_recovery import compute_revenue_and_recovery
from models.source_prioritization import prioritize_and_select_sources
from models.scenario_assessment import assess_and_rank_scenarios

__all__ = [
    "load_parameters",
    "load_weights",
    "load_agents_registry",
    "forecast_demand",
    "assess_source_availability",
    "compute_distance_and_factor",
    "haversine_km",
    "compute_elevation_factor",
    "compute_capex",
    "compute_opex",
    "compute_revenue_and_recovery",
    "prioritize_and_select_sources",
    "assess_and_rank_scenarios",
]

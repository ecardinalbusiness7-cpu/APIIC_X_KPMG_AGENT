"""
Unit tests and Reference Test Case (Section 5) for the APIIC Decision Support Framework.
Compatible with both `pytest` and `python3 -m unittest`.
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from models.gis_distance import compute_distance_and_factor
from models.elevation_energy import compute_elevation_factor
from models.infrastructure_capex import compute_capex
from models.operating_cost import compute_opex
from models.revenue_recovery import compute_revenue_and_recovery
from agents.water_source_agent import WaterSourceAgent, CORE_ESTATES
from agents.revenue_agent import RevenueAgent
from agents.project_agent import ProjectMonitoringAgent
from agents.investor_agent import InvestorFacilitationAgent


def assert_within_pct(actual: float, expected: float, pct: float = 0.5, label: str = ""):
    tol = abs(expected) * (pct / 100.0)
    diff = abs(actual - expected)
    if diff > tol:
        raise AssertionError(f"{label}: actual={actual} vs expected={expected} (diff={diff:.4f} > {tol:.4f})")


class TestAPIICReferenceAndModels(unittest.TestCase):
    def test_worked_checks_section_5(self):
        # CAPEX Tirupati STP to Sri City: 93.2 * 2 * 1.40 = 261 Cr
        capex_res = compute_capex(distance_km=93.2, existing_infra="N")
        assert_within_pct(capex_res["capex_Cr"], 261.0, 0.5, "CAPEX Tirupati STP -> Sri City")

        # OPEX Tirupati STP to Sri City: 20 * 0.70 * 1.20 * 0.75 = 12.6 Cr/yr
        opex_res = compute_opex(flow_mld=20.0, distance_factor=1.20, elevation_factor=0.75, base_opex_per_mld=0.70)
        assert_within_pct(opex_res["opex_Cr_yr"], 12.6, 0.5, "OPEX Tirupati STP -> Sri City")

        # Revenue Kandaleru to Sri City: 24 * 1000 * 365 * 60 * 0.80 / 1e7 = ~42 Cr/yr
        rev_res = compute_revenue_and_recovery(flow_mld=24.0, tariff_per_kl=60.0, collection_efficiency=0.80)
        assert_within_pct(rev_res["revenue_Cr_yr"], 42.048, 0.5, "Revenue Kandaleru -> Sri City")

        # Factors: Kandaleru to Sri City (152.6 km -> 1.35, -150.9 m drop -> 0.75)
        d_kand = compute_distance_and_factor(distance_km=152.6)
        self.assertEqual(d_kand["distance_factor"], 1.35)
        e_kand = compute_elevation_factor(elevation_diff_m=-150.9)
        self.assertEqual(e_kand["elevation_factor"], 0.75)

        # SPVB to Kopparthy: 342 m rise -> 1.30
        e_spvb = compute_elevation_factor(elevation_diff_m=342.0)
        self.assertEqual(e_spvb["elevation_factor"], 1.30)

    def test_haversine_fallback(self):
        res = compute_distance_and_factor(
            distance_km=None,
            source_lat=17.6868,
            source_lon=83.2185,
            estate_lat=18.1320,
            estate_lon=83.6210,
        )
        self.assertTrue(res["estimated"])
        self.assertGreater(res["distance_km"], 50.0)

    def test_validation_catches_seeded_errors(self):
        agent = WaterSourceAgent()
        dq = agent.validate()
        self.assertGreaterEqual(dq["total_issues"], 4)
        self.assertGreaterEqual(dq["high_severity"], 3)
        datasets_flagged = {i["dataset"] for i in dq["issues"]}
        self.assertIn("estates.csv", datasets_flagged)
        self.assertIn("demand.csv", datasets_flagged)
        self.assertIn("sources.csv", datasets_flagged)
        self.assertIn("tariffs.csv", datasets_flagged)

    def test_reference_pipeline_2027_bau(self):
        agent = WaterSourceAgent()
        res = agent.run(params={"year": 2027, "scenario": "BAU", "estate_ids": CORE_ESTATES})
        totals = res["totals"]

        self.assertEqual(totals["total_demand_MLD"], 168.0)
        self.assertEqual(totals["total_supplied_MLD"], 168.0)
        self.assertEqual(totals["total_unmet_gap_MLD"], 0.0)
        assert_within_pct(totals["total_capex_Cr"], 552.7, 0.5, "Total CAPEX 2027 BAU")
        assert_within_pct(totals["total_opex_Cr_yr"], 148.9, 0.5, "Total OPEX 2027 BAU")

        by_est = {e["estate_id"]: e for e in res["estate_assessments"]}
        assert_within_pct(by_est["EST_SRICITY"]["capex_Cr"], 261.0, 0.5, "Sri City CAPEX")
        assert_within_pct(by_est["EST_SRICITY"]["opex_Cr_yr"], 32.0, 0.5, "Sri City OPEX")
        assert_within_pct(by_est["EST_ORVAKAL"]["capex_Cr"], 72.8, 0.5, "Orvakal CAPEX")
        assert_within_pct(by_est["EST_ORVAKAL"]["opex_Cr_yr"], 39.5, 0.6, "Orvakal OPEX")
        assert_within_pct(by_est["EST_KOPPARTHY"]["capex_Cr"], 39.2, 0.5, "Kopparthy CAPEX")
        assert_within_pct(by_est["EST_KOPPARTHY"]["opex_Cr_yr"], 46.4, 0.5, "Kopparthy OPEX")
        assert_within_pct(by_est["EST_NAIDUPETA"]["capex_Cr"], 179.7, 0.5, "Naidupeta CAPEX")
        assert_within_pct(by_est["EST_NAIDUPETA"]["opex_Cr_yr"], 17.7, 0.6, "Naidupeta OPEX")
        self.assertEqual(by_est["EST_HINDUPUR"]["capex_Cr"], 0.0)
        assert_within_pct(by_est["EST_HINDUPUR"]["opex_Cr_yr"], 13.3, 0.5, "Hindupur OPEX")

    def test_scenario_ranking_and_whatif(self):
        agent = WaterSourceAgent()
        res = agent.run(params={"year": 2027, "scenario": "BAU", "estate_ids": CORE_ESTATES})
        scenarios = res["scenario_ranking"]["ranked_scenarios"]
        self.assertEqual(len(scenarios), 7)
        desal_15 = next(s for s in scenarios if s["scenario_id"] == "SCN_DESAL_15")
        self.assertFalse(desal_15["viable"])

        # What-if: reuse tariff drops to ₹80/kL and demand increases by 1.25x
        wif = agent.what_if(
            base_params={"year": 2027, "scenario": "BAU", "estate_ids": CORE_ESTATES},
            new_overrides={"reuse_tariff": 80.0},
            who="Test Official",
        )
        self.assertGreater(len(wif["change_log"]), 0)
        self.assertNotEqual(wif["before_totals"]["total_revenue_Cr_yr"], wif["after_totals"]["total_revenue_Cr_yr"])

    def test_interoperable_agents(self):
        rev_agent = RevenueAgent()
        rev_res = rev_agent.run()
        self.assertGreater(rev_res["summary"]["total_arrears_Cr"], 0)

        prj_agent = ProjectMonitoringAgent()
        prj_res = prj_agent.run()
        self.assertGreater(prj_res["summary"]["delayed_or_at_risk"], 0)

        inv_agent = InvestorFacilitationAgent()
        inv_res = inv_agent.run(params={"required_water_MLD": 4.0, "required_land_acres": 50.0, "role": "senior_management"})
        self.assertEqual(len(inv_res["matches"]), 5)


if __name__ == "__main__":
    unittest.main(verbosity=2)

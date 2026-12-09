"""Comprehensive unit & integration tests for FM-001 to FM-100 and Sri City 50 MLD chain."""

from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.financial_suite import (
    FINANCIAL_MODELS_REGISTRY,
    list_financial_models,
    run_financial_model,
    run_financial_chain,
    select_financial_models,
)
from models.taxonomy import BUSINESS_PILLARS, MODEL_TYPES, MODELS_REGISTRY
from agents.llm_orchestrator import LLMOrchestrator


class TestFinancialModels100(unittest.TestCase):
    def test_all_100_models_registered_with_valid_taxonomy(self) -> None:
        self.assertEqual(len(FINANCIAL_MODELS_REGISTRY), 100)
        for i in range(1, 101):
            fid = f"FM-{i:03d}"
            self.assertIn(fid, FINANCIAL_MODELS_REGISTRY)
            self.assertIn(fid, MODELS_REGISTRY)
            meta = FINANCIAL_MODELS_REGISTRY[fid]
            self.assertIn(meta["level"], ("Basic", "Intermediate", "Advanced"))
            self.assertIn(meta["model_type"], MODEL_TYPES)
            self.assertTrue(len(meta["pillars"]) >= 1)
            for p in meta["pillars"]:
                self.assertIn(p, BUSINESS_PILLARS)

    def test_all_100_models_missing_inputs_never_invent(self) -> None:
        for i in range(1, 101):
            fid = f"FM-{i:03d}"
            meta = FINANCIAL_MODELS_REGISTRY[fid]
            if not meta["required_inputs"]:
                continue
            res = run_financial_model(fid, {})
            self.assertEqual(res.get("status"), "missing_inputs", f"{fid} did not return missing_inputs on empty dict")
            self.assertTrue(len(res.get("missing_inputs", [])) >= 1)

    def test_hand_calculated_models_and_assumptions_tag(self) -> None:
        # FM-001: 31.50 Cr / (50 MLD * 365 days * 1000 kL) -> Rs 17.26/kL
        r1 = run_financial_model("FM-001", {"annual_opex_cr": 31.50, "annual_volume_mld": 50.0})
        self.assertEqual(r1["status"], "ok")
        self.assertAlmostEqual(r1["unit_cost_rs_per_kl"], 17.26, places=2)

        # FM-003: 50 MLD * 365 * 96 Rs/kL * 0.80 / 10000 = 140.16 Cr
        r3 = run_financial_model("FM-003", {"volume_mld": 50.0, "tariff_rs_per_kl": 96.0, "collection_efficiency": 0.80})
        self.assertEqual(r3["status"], "ok")
        self.assertAlmostEqual(r3["annual_revenue_cr"], 140.16, places=2)

        # FM-016: NPV of [-100, 60, 60] at default 10% = -100 + 60/1.1 + 60/1.21 = 4.13 Cr
        r16 = run_financial_model("FM-016", {"cashflows": [-100.0, 60.0, 60.0]})
        self.assertEqual(r16["status"], "ok")
        self.assertAlmostEqual(r16["npv_cr"], 4.13, places=1)
        self.assertIn("to be validated by APIIC", str(r16["assumptions_used"]))

        # FM-017: IRR of [-100, 110] = 10.0%
        r17 = run_financial_model("FM-017", {"cashflows": [-100.0, 110.0]})
        self.assertEqual(r17["status"], "ok")
        self.assertAlmostEqual(r17["irr_pct"], 10.0, places=1)

        # FM-085: 261 * (50/20)^0.65 = 473.48 Cr
        r85 = run_financial_model("FM-085", {"ref_capex_cr": 261.0, "ref_capacity_mld": 20.0, "target_capacity_mld": 50.0})
        self.assertEqual(r85["status"], "ok")
        self.assertAlmostEqual(r85["estimated_capex_cr"], 473.48, places=1)

    def test_zero_and_negative_cashflow_edge_cases(self) -> None:
        # All positive cashflows -> IRR None (no sign change)
        r_no_sign = run_financial_model("FM-017", {"cashflows": [10.0, 20.0, 30.0]})
        self.assertEqual(r_no_sign["status"], "ok")
        self.assertIsNone(r_no_sign["irr_pct"])

        # Unrecovered capital -> discounted payback None
        r_no_pb = run_financial_model("FM-019", {"cashflows": [-500.0, 10.0, 10.0]})
        self.assertEqual(r_no_pb["status"], "ok")
        self.assertIsNone(r_no_pb["discounted_payback_years"])

    def test_fixed_seed_repeatability(self) -> None:
        p68 = {"capex_cr": 100.0, "annual_revenue_cr": 35.0, "annual_opex_cr": 15.0, "simulations": 300}
        a = run_financial_model("FM-068", p68)
        b = run_financial_model("FM-068", p68)
        self.assertEqual(a["status"], "ok")
        self.assertEqual(a["p50_npv_cr"], b["p50_npv_cr"])
        self.assertEqual(a["p10_npv_cr"], b["p10_npv_cr"])

        p98 = {"tariff_rs_per_kl": 96, "unit_opex_rs_per_kl": 35, "capex_cr": 250, "base_demand_mld": 50, "simulations": 300}
        c = run_financial_model("FM-098", p98)
        d = run_financial_model("FM-098", p98)
        self.assertEqual(c["status"], "ok")
        self.assertEqual(c, d)

    def test_chaining_and_intent_selection(self) -> None:
        chain = run_financial_chain(
            ["FM-085", "FM-003", "FM-075"],
            {
                "ref_capex_cr": 261.0,
                "ref_capacity_mld": 20.0,
                "target_capacity_mld": 50.0,
                "volume_mld": 50.0,
                "tariff_rs_per_kl": 96.0,
                "collection_efficiency": 0.80,
                "annual_opex_cr": 31.50,
                "tariff_change_pct": -10.0,
            },
        )
        self.assertEqual(chain["status"], "ok")
        self.assertEqual(len(chain["executed_models"]), 3)
        self.assertTrue(len(chain["chain_sequence"]) >= 2)
        self.assertEqual(select_financial_models("What is the weather in Tokyo?"), [])
        self.assertIn("FM-016", select_financial_models("Calculate NPV and IRR for this plant"))

    def test_end_to_end_sri_city_50mld_prompt(self) -> None:
        orch = LLMOrchestrator()
        q = "Is a 50 MLD recycled water plant at Sri City worth building? Show the return, payback and what happens if tariffs fall by 10%."
        res = orch.ask(q, direct_mode=True)
        self.assertEqual(res["mode"], "offline_deterministic")
        self.assertTrue(res["validation"]["passed"])
        df = res["decision_flow"]
        s3_models = df["steps"]["step3_identify"]["models"]
        self.assertGreaterEqual(len(s3_models), 4)
        self.assertIn("to be validated by APIIC", " ".join(df["steps"]["step6_review"]["assumptions"]))
        self.assertTrue(len(df["pillars"]) >= 2)
        self.assertLess(len(df["pillars"]), 6)

    def test_existing_live_models_unchanged(self) -> None:
        orch = LLMOrchestrator()
        r = orch.ask("What is the 2027 water supply plan for our five priority districts, and which option gives the best value for money?", direct_mode=True)
        self.assertTrue(r["validation"]["passed"])
        self.assertIn("CAPEX", r["answer"])


if __name__ == "__main__":
    unittest.main()

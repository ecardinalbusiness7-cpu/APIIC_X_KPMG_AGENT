"""Tests for real-time single-line status & output SSE events in LLMOrchestrator.ask_stream."""

from __future__ import annotations

import os
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.llm_orchestrator import LLMOrchestrator, _STREAM_TL, _stream_record_tool_result


class TestStreamingProgress(unittest.TestCase):
    def setUp(self) -> None:
        self.orch = LLMOrchestrator()

    def test_no_tool_scope_guard_skips_unused_stages(self) -> None:
        events = list(self.orch.ask_stream("What is the weather in Tokyo?", direct_mode=True))
        stages = [e.get("stage") for e in events if e.get("type") == "status"]
        self.assertEqual(stages, ["Prompt received", "Preparing output"])
        self.assertEqual(events[-1]["type"], "complete")

    def test_chained_models_stream_order_and_exact_answer_match(self) -> None:
        q = "Is a 50 MLD recycled water plant at Sri City worth building? Show the return, payback and what happens if tariffs fall by 10%."
        events = list(self.orch.ask_stream(q, direct_mode=True))
        complete_ev = [e for e in events if e.get("type") == "complete"][0]
        payload = complete_ev["payload"]

        streamed_text = "".join(e["text"] for e in events if e.get("type") == "output_chunk")
        self.assertEqual(streamed_text, payload["answer"])

        direct_res = self.orch.ask(q, direct_mode=True)
        self.assertEqual(payload["answer"], direct_res["answer"])
        self.assertEqual(payload["decision_flow"], direct_res["decision_flow"])

        model_details = [e["detail"] for e in events if e.get("type") == "status" and e.get("stage") == "Applying model"]
        self.assertEqual(len(model_details), 9)
        self.assertTrue(model_details[0].startswith("FM-085") and "(1 of 9)" in model_details[0])
        self.assertTrue(model_details[-1].startswith("FM-075") and "(9 of 9)" in model_details[-1])

    def test_standard_pipeline_streams_all_stages(self) -> None:
        q = "How much capital investment (CAPEX) is required to close the 2027 water supply gap across Andhra Pradesh districts?"
        events = list(self.orch.ask_stream(q, direct_mode=True))
        stages = [e.get("stage") for e in events if e.get("type") == "status"]
        self.assertIn("Prompt received", stages)
        self.assertIn("Searching through data", stages)
        self.assertIn("Analysing", stages)
        self.assertIn("Applying business pillar", stages)
        self.assertIn("Applying model", stages)
        self.assertIn("Preparing output", stages)

    def test_tool_warning_event_on_tool_error(self) -> None:
        recorded = []
        _STREAM_TL.callback = recorded.append
        _STREAM_TL.state = {}
        try:
            _stream_record_tool_result("nonexistent_tool", {"error": "boom"})
        finally:
            _STREAM_TL.callback = None
            _STREAM_TL.state = None
        self.assertEqual(len(recorded), 1)
        self.assertEqual(recorded[0]["type"], "status")
        self.assertTrue(recorded[0]["is_warning"])
        self.assertIn("Could not complete this step", recorded[0]["stage"])

    def test_fatal_error_event_on_unhandled_exception(self) -> None:
        with patch.object(self.orch, "ask", side_effect=RuntimeError("simulated crash")):
            events = list(self.orch.ask_stream("Sri City water demand", direct_mode=True))
        self.assertEqual(events[-1]["type"], "fatal_error")
        self.assertIn("simulated crash", events[-1]["message"])


if __name__ == "__main__":
    unittest.main()

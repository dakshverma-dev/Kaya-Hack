import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from kitproof import model_baseline as baseline


class ModelProtocolTests(unittest.TestCase):
    def test_expected_answers_never_reach_model(self):
        with patch.object(baseline, "_post") as post:
            with self.assertRaises(ValueError):
                baseline.single_prompt({"expected": {"promised_halls": ["A"]}})
            post.assert_not_called()

    def test_malformed_model_result_is_not_repaired_or_promised(self):
        raw = {"message": {"content": json.dumps({"proposal": {
            "promised_halls": ["A"], "assignments": {"A": "invented"}}})}}
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"KITPROOF_BASELINE_RECORDS": folder}), patch.object(baseline, "_post", return_value=raw):
            result = baseline.single_prompt({"requirements": {"A": 1}})
            self.assertEqual(result["proposal"]["promised_halls"], [])
            self.assertTrue(result["human_review_required"])
            self.assertIn("unit-ID lists", result["system_error"])
            saved = json.loads(next(Path(folder).glob("*.json")).read_text())
            self.assertEqual(saved["response"], raw)
            self.assertEqual(saved["request"]["format"], baseline.OUTPUT_SCHEMA)

    def test_valid_model_decision_is_preserved_without_candidate_calls(self):
        expected = {"proposal": {"promised_halls": ["B"], "assignments": {"B": ["J17"]}},
                    "halls": {"B": {}}, "findings": [{"unit_id": "J17", "status": "located", "evidence": ["test:row1"]}],
                    "review_requests": [], "human_review_required": False, "next_useful_check": None}
        raw = {"message": {"content": json.dumps(expected)}, "done_reason": "stop"}
        with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ, {"KITPROOF_BASELINE_RECORDS": folder}), patch.object(baseline, "_post", return_value=raw) as post:
            result = baseline.single_prompt({"requirements": {"B": 1}})
            self.assertNotIn("system_error", result)
            self.assertEqual(result["proposal"], expected["proposal"])
            self.assertEqual(post.call_count, 1)


if __name__ == "__main__":
    unittest.main()

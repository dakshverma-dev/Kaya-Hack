"""Tests for the transport-agnostic tool layer (kitproof/tools.py)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kitproof.tools import observe_delivery, assess_staging, explain_change  # noqa: E402


def obs(unit, station, t, accepted=True, quality="legible", unit_id=None):
    return {
        "event_id": f"ev-{unit}-{t}",
        "station": station,
        "image_hash": f"h-{unit}-{t}",
        "time": t,
        "unit_id": unit if unit_id is None else unit_id,
        "evidence_quality": quality,
        "contents_accepted": accepted,
        "source": f"photo:{station}#{unit}",
    }


BASE = {"requirements": {"A": 2, "B": 1}, "priority": ["A", "B"]}


class TestTools(unittest.TestCase):

    def test_assess_staging_b_only_with_evidence(self):
        payload = dict(BASE, observations=[obs("J17", "G1", 1), obs("J17", "R1", 2)])
        out = assess_staging(payload)
        self.assertEqual(out["proposal"]["promised_halls"], ["B"])
        self.assertEqual(out["halls"]["B"]["status"], "ready")
        self.assertEqual(out["halls"]["A"]["status"], "not_ready")
        self.assertEqual(out["eligible_units"], ["J17"])          # deduped
        # the one promised unit carries both photos as evidence
        j17 = next(f for f in out["findings"] if f["unit_id"] == "J17")
        self.assertEqual(j17["status"], "located")
        self.assertEqual(len(j17["evidence"]), 2)

    def test_next_useful_check_prefers_a_check_that_changes_the_plan(self):
        payload = dict(
            BASE,
            observations=[
                obs("J17", "R1", 2),
                obs("J20", "R2", 2, accepted=False),  # contents unverified
            ],
        )
        out = assess_staging(payload)
        self.assertEqual(out["proposal"]["promised_halls"], ["B"])
        check = out["next_useful_check"]
        self.assertIsNotNone(check)
        self.assertEqual(check["unit_id"], "J20")
        self.assertTrue(check["would_change_plan"])               # verifying J20 would unlock A

    def test_observe_delivery_reports_unreadable_without_increment(self):
        payload = dict(
            BASE,
            observations=[obs("x", "R2", 1, quality="unreadable", unit_id=None)],
        )
        out = observe_delivery(payload)
        self.assertEqual(out["eligible_units"], [])
        self.assertTrue(len(out["review_requests"]) >= 1)

    def test_explain_change_b_to_a_when_j18_arrives(self):
        old = dict(BASE, observations=[obs("J17", "R1", 2)])
        new = dict(BASE, observations=[obs("J17", "R1", 2), obs("J18", "R2", 3)])
        out = explain_change(old, new)
        self.assertEqual(out["before_proposal"], ["B"])
        self.assertEqual(out["after_proposal"], ["A"])
        self.assertIn("J18", out["eligibility_gained"])
        self.assertIn("proposal changed", out["reason"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

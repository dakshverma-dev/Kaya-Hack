import unittest
from kitproof.tools import assess_staging, observe_delivery, explain_change


class EvidenceScoreTests(unittest.TestCase):
    def scene(self, *, accepted=True, station="R1", events=None):
        return {"requirements": {"A": 1}, "priority": ["A"], "observations": [
            {"event_id": "one", "unit_id": "J17", "station": station, "time": 1,
             "image_hash": "test", "contents_accepted": accepted, "source": "photo:one"}],
             "events": events or []}

    def test_complete_evidence_has_explicit_score_and_no_probability_claim(self):
        scene = self.scene()
        for result in (assess_staging(scene), observe_delivery(scene), explain_change(scene, scene)):
            self.assertEqual(result["confidence"]["score"], 100)
            self.assertFalse(result["confidence"]["calibrated_probability"])

    def test_missing_contents_lowers_coverage_and_still_blocks_stock(self):
        result = assess_staging(self.scene(accepted=False))
        self.assertEqual(result["findings"][0]["confidence_score"], 66.7)
        self.assertFalse(result["findings"][0]["evidence_checks"]["accepted_contents"])
        self.assertEqual(result["proposal"]["promised_halls"], [])

    def test_high_evidence_score_never_overrides_a_hold(self):
        result = assess_staging(self.scene(events=[
            {"type": "quarantined", "unit_id": "J17", "time": 2, "source": "hold:one"}]))
        self.assertEqual(result["findings"][0]["confidence_score"], 100)
        self.assertEqual(result["findings"][0]["status"], "quarantined")
        self.assertEqual(result["proposal"]["promised_halls"], [])

    def test_unknown_label_has_zero_evidence_score_and_requests_review(self):
        scene = self.scene()
        scene["observations"][0].update(unit_id=None, evidence_quality="unreadable")
        result = assess_staging(scene)
        self.assertEqual(result["confidence"]["score"], 0)
        self.assertTrue(result["human_review_required"])


if __name__ == "__main__":
    unittest.main()

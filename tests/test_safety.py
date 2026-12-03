"""Regression tests for stock safety and consequential human handoffs."""
import unittest

from kitproof.tools import assess_staging
from kitproof.models import StockEvent, ISSUED, RELEASED
from kitproof.eligibility import resolve_eligibility
from test_decision import accepted


def observation(unit="J17", **kwargs):
    return dict(event_id="obs-" + unit, unit_id=unit, station="R1", image_hash="hash",
                time=1, evidence_quality="legible", contents_accepted=True, source="photo:test", **kwargs)


class SafetyTests(unittest.TestCase):
    def test_evaluation_slip_count_claim_is_ignored(self):
        out = assess_staging({"requirements": {"A": 2, "B": 1}, "priority": ["A", "B"],
                              "slip": {"count": 3}, "observations": [observation()]})
        self.assertEqual(out["eligible_units"], ["J17"])
        self.assertEqual(out["proposal"]["promised_halls"], ["B"])

    def test_unknown_label_has_a_sourced_next_check_without_promising_new_stock(self):
        out = assess_staging({"requirements": {"A": 1}, "observations": [
            dict(observation(), unit_id=None, evidence_quality="unreadable", station="R2")]})
        self.assertEqual(out["proposal"]["promised_halls"], [])
        self.assertTrue(out["human_review_required"])
        self.assertEqual(out["next_useful_check"]["station"], "R2")
        self.assertEqual(out["next_useful_check"]["source"], "photo:test")
        self.assertFalse(out["next_useful_check"]["would_change_plan"])

    def test_unranked_tie_is_returned_to_human_without_an_arbitrary_promise(self):
        out = assess_staging({"requirements": {"A": 1, "B": 1}, "observations": [observation()]})
        self.assertTrue(out["human_review_required"])
        self.assertEqual(out["tied_plans"], [["A"], ["B"]])
        self.assertEqual(out["proposal"]["promised_halls"], [])

    def test_equal_schedule_priorities_do_not_invent_an_order(self):
        out = assess_staging({"requirements": {"A": 1, "B": 1}, "priority_groups": [["A", "B"]],
                              "observations": [observation()]})
        self.assertEqual(out["tied_plans"], [["A"], ["B"]])

    def test_complete_material_list_includes_rails(self):
        data = {"requirements": {"A": {"C": 1, "rail": 1}}, "priority": ["A"],
                "observations": [observation()]}
        self.assertEqual(assess_staging(data)["proposal"]["promised_halls"], [])
        data["observations"].append(observation("RA1", item_id="rail"))
        self.assertEqual(assess_staging(data)["proposal"]["promised_halls"], ["A"])
        data["events"] = [{"type": "quarantined", "unit_id": "RA1", "time": 2, "source": "ledger:hold"}]
        self.assertEqual(assess_staging(data)["proposal"]["promised_halls"], [])

    def test_missing_location_cannot_create_pickable_stock(self):
        out = assess_staging({"requirements": {"A": 1}, "observations": [dict(observation(), station="")]})
        self.assertEqual(out["eligible_units"], [])

    def test_json_string_false_cannot_accept_contents(self):
        with self.assertRaises(ValueError):
            assess_staging({"observations": [dict(observation(), contents_accepted="false")]})

    def test_conflicting_reservations_fail_instead_of_reassigning(self):
        with self.assertRaisesRegex(ValueError, "Conflicting reservations"):
            assess_staging({"requirements": {"A": 1, "B": 1}, "observations": [observation()],
                            "reservations": [{"unit_id": "J17", "hall": h} for h in ("A", "B")]})

    def test_reserved_stock_event_keeps_its_owner(self):
        out = assess_staging({"requirements": {"A": 1, "B": 1}, "priority": ["A", "B"],
                              "observations": [observation()],
                              "events": [{"type": "reserved", "unit_id": "J17", "hall": "B", "time": 2}]})
        self.assertEqual(out["proposal"]["promised_halls"], ["B"])

    def test_later_release_cannot_reverse_an_issue(self):
        result = resolve_eligibility([accepted("J17", "R1", 1)],
            [StockEvent(ISSUED, "J17", 2), StockEvent(RELEASED, "J17", 3)])
        self.assertNotIn("J17", result.eligible_unit_ids)

    def test_gap_uses_the_remaining_stock_after_promises(self):
        out = assess_staging({"requirements": {"A": 2, "B": 1}, "priority": ["A", "B"],
                              "observations": [observation(), observation("J18")]})
        self.assertEqual(out["halls"]["B"]["gap"], 1)

    def test_unknown_item_never_fills_a_known_bom_line(self):
        out = assess_staging({"requirements": {"A": {"C": 1}},
                              "observations": [observation(item_id="unknown")]})
        self.assertEqual(out["proposal"]["assignments"], {})

    def test_negative_or_fractional_requirements_are_rejected(self):
        for qty in (-1, 0, 1.5, True, "2"):
            with self.subTest(qty=qty), self.assertRaises(ValueError):
                assess_staging({"requirements": {"A": qty}})

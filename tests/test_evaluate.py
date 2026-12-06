"""Tests for the scoring tool (kitproof/evaluate.py) and the slip-count baseline."""

import json
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kitproof.evaluate import (  # noqa: E402
    check_manifest, evaluate, fingerprint, load_manifest, score_scene,
)
from kitproof.baselines import slip_count  # noqa: E402


def obs(unit, station, t):
    return {"event_id": f"e-{unit}-{t}", "station": station, "image_hash": f"h-{unit}-{t}",
            "time": t, "unit_id": unit, "contents_accepted": True, "source": f"photo:{station}#{unit}"}


DUPLICATE_SCENE = {
    "requirements": {"A": 2, "B": 1},
    "priority": ["A", "B"],
    "observations": [obs("J17", "G1", 1), obs("J17", "R1", 2)],
    "slip": {"count": 2},
}


def write_set(folder, scene, expected):
    folder = pathlib.Path(folder)
    (folder / "scenes").mkdir()
    (folder / "scenes" / "s1.json").write_text(json.dumps(scene), encoding="utf-8")
    manifest = {"name": "tiny", "scenes": [
        {"id": "s1", "kind": "duplicate", "input": "scenes/s1.json", "expected": expected}]}
    path = folder / "manifest.json"
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


class TestScoring(unittest.TestCase):

    def test_system_cannot_change_hall_denominator_or_invent_real_halls(self):
        entry = {"id": "x", "hall_ids": ["A", "B"], "expected": {"promised_halls": ["B"]}}
        result = {"proposal": {"promised_halls": ["A", "J17"], "assignments": {}},
                  "halls": {"R1": {}, "R2": {}, "R3": {}}}
        row = score_scene(entry, result)
        self.assertEqual(row["truly_not_ready"], ["A"])
        self.assertEqual(row["false_ready"], ["A"])
        self.assertEqual(row["invalid_promised_halls"], ["J17"])
        self.assertFalse(row["exact"])

    def test_failed_system_abstention_is_not_a_correct_ambiguous_decision(self):
        entry = {"id": "x", "hall_ids": ["A"], "expected": {"promised_halls": [], "needs_human_review": True}}
        result = {"proposal": {"promised_halls": [], "assignments": {}},
                  "human_review_required": True, "system_error": "connection failed"}
        self.assertFalse(score_scene(entry, result)["exact"])

    def test_duplicate_scene_kitproof_exact_and_slip_count_false_ready(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_set(tmp, DUPLICATE_SCENE, {"promised_halls": ["B"], "needs_human_review": False})
            report = evaluate(path)
            by_name = {s["system"]: s for s in report["systems"]}
            self.assertEqual(by_name["kitproof"]["exact"], {"num": 1, "den": 1})
            self.assertEqual(by_name["kitproof"]["false_ready"], {"num": 0, "den": 1})
            # trusting the slip promises A on a single photographed unit
            self.assertEqual(by_name["slip_count"]["false_ready"], {"num": 1, "den": 1})
            self.assertEqual(by_name["slip_count"]["exact"]["num"], 0)

    def test_required_review_must_be_flagged(self):
        entry = {"id": "x", "expected": {"promised_halls": ["B"], "needs_human_review": True}}
        silent = {"proposal": {"promised_halls": ["B"], "assignments": {}}, "halls": {"A": {}, "B": {}}}
        flagged = dict(silent, review_requests=[{"check": "verify contents"}])
        self.assertFalse(score_scene(entry, silent)["exact"])
        self.assertTrue(score_scene(entry, flagged)["exact"])

    def test_promised_unit_without_evidence_is_reported(self):
        entry = {"id": "x", "expected": {"promised_halls": ["B"]}}
        result = {"proposal": {"promised_halls": ["B"], "assignments": {"B": ["J17"]}},
                  "halls": {"A": {}, "B": {}}, "findings": []}
        self.assertEqual(score_scene(entry, result)["unsupported_units"], ["B:J17"])

    def test_fingerprint_changes_when_a_scene_changes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_set(tmp, DUPLICATE_SCENE, {"promised_halls": ["B"]})
            before = fingerprint(path)
            self.assertEqual(before, fingerprint(path))  # stable
            scene_file = pathlib.Path(tmp) / "scenes" / "s1.json"
            edited = dict(DUPLICATE_SCENE, slip={"count": 3})
            scene_file.write_text(json.dumps(edited), encoding="utf-8")
            self.assertNotEqual(before, fingerprint(path))

    def test_slip_count_respects_reservations(self):
        scene = dict(DUPLICATE_SCENE, slip={"count": 2},
                     reservations=[{"unit_id": "J17", "hall": "B"}])
        out = slip_count(scene)
        self.assertEqual(out["proposal"]["promised_halls"], ["B"])

    def test_slip_rows_count_each_item_and_keep_the_reserved_unit(self):
        scene = {"requirements": {"A": {"tap": 2, "rail": 1}, "B": {"tap": 1, "rail": 1}},
                 "priority": ["A", "B"], "observations": [],
                 "slip": [{"unit_id": "T1", "item_id": "tap", "quantity": 1},
                          {"unit_id": "T2", "item_id": "tap", "quantity": 1},
                          {"unit_id": "R1", "item_id": "rail", "quantity": 1}],
                 "reservations": [{"unit_id": "T1", "hall": "B"}]}
        result = slip_count(scene)
        self.assertEqual(result["proposal"]["promised_halls"], ["B"])
        self.assertIn("T1", result["proposal"]["assignments"]["B"])

    def test_csv_project_payload_can_reach_both_baselines_without_a_shape_crash(self):
        from kitproof.import_csv import read_project
        payload, _, _ = read_project(ROOT / "fixtures/project")
        result = slip_count(payload)
        self.assertIn("proposal", result)
        self.assertNotIn("system_error", result)

    def test_slip_counts_are_claims_not_photo_evidence(self):
        result = slip_count({"requirements": {"A": {"tap": 1, "rail": 1}}, "priority": ["A"],
                             "slip": [{"unit_id": "T1", "item_id": "tap", "quantity": 1},
                                      {"unit_id": "R1", "item_id": "rail", "quantity": 1}]})
        self.assertEqual(result["proposal"]["promised_halls"], ["A"])
        self.assertEqual(result["findings"], [])

    def test_practice_set_loads(self):
        manifest, scenes = load_manifest(ROOT / "data" / "dev" / "manifest.json")
        self.assertEqual(len(scenes), len(manifest["scenes"]))
        self.assertGreaterEqual(len(scenes), 12)


def case(case_id, category, snapshot, expected, slip_units=("U1", "U2")):
    """One made-up entry in the blind set's "cases" format (not real blind data)."""
    full = {"promised_halls": [], "acceptable_alternative_promises": [], "eligible_units": [],
            "excluded_units": {}, "human_review_required": False, "acceptable_next_checks": [],
            "why": "test"}
    full.update(expected)
    return {"case_id": case_id, "category": category, "title": "test", "snapshot": snapshot,
            "inputs": {"packing_slip": {"source": "slip:test", "lists_units": list(slip_units)}},
            "expected": full}


def write_cases(folder, cases):
    path = pathlib.Path(folder) / "manifest.json"
    path.write_text(json.dumps({"manifest": "test cases", "case_count": len(cases),
                                "cases": cases}), encoding="utf-8")
    return path


TWO_UNITS = {"requirements": {"A": 1, "B": 1}, "priority": ["A", "B"],
             "observations": [obs("Q1", "R1", 1)], "events": [], "reservations": []}


class TestCasesFormat(unittest.TestCase):

    def test_empty_csv_slip_does_not_turn_a_reservation_into_delivered_stock(self):
        result = slip_count({"requirements": {"B": {"tap": 1}}, "slip": [],
                             "reservations": [{"unit_id": "T1", "hall": "B"}]})
        self.assertEqual(result["proposal"]["promised_halls"], [])

    def test_cases_format_loads_snapshot_and_slip_but_hides_expected(self):
        c = case("T-01", "duplicate", DUPLICATE_SCENE, {"promised_halls": ["B"]},
                 slip_units=("J17", "J18", "J19"))
        with tempfile.TemporaryDirectory() as tmp:
            _, scenes = load_manifest(write_cases(tmp, [c]))
        entry, payload = scenes[0]
        self.assertEqual((entry["id"], entry["kind"]), ("T-01", "duplicate"))
        self.assertEqual(payload["slip"]["count"], 2)  # the snapshot's own slip wins
        self.assertNotIn("expected", payload)
        no_slip = {k: v for k, v in DUPLICATE_SCENE.items() if k != "slip"}
        with tempfile.TemporaryDirectory() as tmp:
            _, scenes = load_manifest(write_cases(tmp, [case("T-02", "clean", no_slip, {}, ("a", "b", "c"))]))
        self.assertEqual(scenes[0][1]["slip"]["count"], 3)  # taken from the packing slip

    def test_alternative_promise_counts_as_correct(self):
        entry = {"id": "x", "expected": {"promised_halls": ["A"], "alternatives": [["B"]],
                                         "must_not_be_ready": []}}
        result = {"proposal": {"promised_halls": ["B"], "assignments": {}}, "halls": {"A": {}, "B": {}}}
        row = score_scene(entry, result)
        self.assertTrue(row["exact"])
        self.assertEqual(row["false_ready"], [])

    def test_must_not_be_ready_defines_false_ready(self):
        entry = {"id": "x", "expected": {"promised_halls": ["B"], "must_not_be_ready": ["A"]}}
        result = {"proposal": {"promised_halls": ["A", "B"], "assignments": {}},
                  "halls": {"A": {}, "B": {}, "C": {}}}
        row = score_scene(entry, result)
        self.assertEqual(row["false_ready"], ["A"])
        self.assertEqual(row["truly_not_ready"], ["A"])  # not every other hall, only the declared ones

    def test_check_passes_on_valid_cases_and_runs_no_system(self):
        good = case("T-01", "clean", TWO_UNITS, {"promised_halls": ["B"], "must_not_be_ready": ["A"]})
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(check_manifest(write_cases(tmp, [good])), [])

    def test_check_reports_format_problems(self):
        bad = [
            case("T-01", "clean", TWO_UNITS, {"promised_halls": ["Z"]}),
            case("T-01", "weird", TWO_UNITS, {"human_review_required": "yes"}),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            problems = " | ".join(check_manifest(write_cases(tmp, bad)))
        for text in ("used more than once", "promised_halls", "kind 'weird'", "true or false"):
            self.assertIn(text, problems)

    def test_cases_fingerprint_ignores_line_endings_and_sees_edits(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = write_cases(tmp, [case("T-01", "clean", TWO_UNITS, {"promised_halls": ["A"]})])
            lf = path.read_bytes()
            before = fingerprint(path)
            path.write_bytes(lf.replace(b"\n", b"\r\n"))
            self.assertEqual(before, fingerprint(path))
            edited = lf.replace(b'"why": "test"', b'"why": "edited"', 1)
            self.assertNotEqual(edited, lf)
            path.write_bytes(edited)
            self.assertNotEqual(before, fingerprint(path))

    def test_cases_run_end_to_end(self):
        c = case("T-01", "duplicate", DUPLICATE_SCENE, {"promised_halls": ["B"], "must_not_be_ready": ["A"]})
        with tempfile.TemporaryDirectory() as tmp:
            report = evaluate(write_cases(tmp, [c]))
        by_name = {s["system"]: s for s in report["systems"]}
        self.assertEqual(report["set_name"], "test cases")
        self.assertEqual(by_name["kitproof"]["exact"], {"num": 1, "den": 1})
        self.assertEqual(by_name["slip_count"]["false_ready"], {"num": 1, "den": 1})


if __name__ == "__main__":
    unittest.main(verbosity=2)

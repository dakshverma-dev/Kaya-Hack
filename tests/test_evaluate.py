"""Tests for the scoring tool (kitproof/evaluate.py) and the slip-count baseline."""

import json
import os
import pathlib
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kitproof.evaluate import evaluate, fingerprint, load_manifest, score_scene  # noqa: E402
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

    def test_practice_set_loads(self):
        manifest, scenes = load_manifest(ROOT / "data" / "dev" / "manifest.json")
        self.assertEqual(len(scenes), len(manifest["scenes"]))
        self.assertGreaterEqual(len(scenes), 12)


if __name__ == "__main__":
    unittest.main(verbosity=2)

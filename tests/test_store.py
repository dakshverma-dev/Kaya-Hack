"""CSV provenance, immutable snapshots and replay through the persistent boundary."""
import hashlib
from pathlib import Path
import shutil
import tempfile
import unittest

from kitproof.seed import seed
from kitproof.store import Store, ProjectError


FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "project"


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.database = self.root / "test.sqlite3"
        self.seeded = seed(self.database)
        self.ids = self.seeded["snapshots"]
        self.store = Store(self.database)
        self.addCleanup(self.store.close)

    def bundle(self):
        path = self.root / "csv"
        shutil.copytree(FIXTURE, path)
        return path

    def test_seed_and_restart_are_stable_and_project_scoped(self):
        self.assertEqual(seed(self.database), self.seeded)
        for name, expected in (("b_only", ["B"]), ("j18", ["A"]), ("reserved_b", ["B"])):
            with Store(self.database) as reopened:
                result = reopened.assess("two-halls", self.ids[name])
                self.assertEqual(result["proposal"]["promised_halls"], expected)
                self.assertEqual(result["mode"], "advisory")
        with self.assertRaises(ProjectError):
            self.store.load("another-project", self.ids["b_only"])

    def test_source_rows_and_all_finding_evidence_resolve(self):
        out = self.store.assess("two-halls", self.ids["b_only"])
        for finding in out["findings"]:
            for ref in finding["evidence"]:
                row = self.store.resolve("two-halls", ref)
                self.assertEqual(row["kind"], "csv_row")
                self.assertGreaterEqual(row["row_number"], 2)
        j17 = next(f for f in out["findings"] if f["unit_id"] == "J17")
        kinds = [self.store.resolve("two-halls", ref)["file"] for ref in j17["evidence"]]
        self.assertEqual(kinds.count("observations.csv"), 2)
        self.assertIn("tally.csv", kinds)

    def test_slip_and_tally_without_a_sighting_create_no_free_stock(self):
        path = self.bundle()
        (path / "observations.csv").write_text("event_id,unit_id,station,image_hash,time,evidence_quality\n")
        snap = self.store.import_csv("slip-only", path)
        out = self.store.assess("slip-only", snap)
        self.assertEqual(out["eligible_units"], [])
        self.assertEqual(out["proposal"]["promised_halls"], [])
        self.assertEqual(out["next_useful_check"]["reason"], "unverified")

    def test_quarantined_or_unknown_tally_is_never_pickable(self):
        path = self.bundle()
        original = (path / "tally.csv").read_text(encoding="utf-8-sig")
        for state in ("quarantined", "unknown"):
            (path / "tally.csv").write_text(original.replace("J17,C,1,accepted", f"J17,C,1,{state}"))
            snap = self.store.import_csv("two-halls", path)
            out = self.store.assess("two-halls", snap)
            self.assertNotIn("J17", out["eligible_units"])

    def test_snapshot_cannot_change_a_tally_without_new_source_evidence(self):
        payload = self.store.load("two-halls", self.ids["b_only"])
        payload["tally"][0]["state"] = "quarantined"
        with self.assertRaisesRegex(ProjectError, "does not match its source row"):
            self.store.save("two-halls", payload)

    def test_duplicate_observation_returns_same_snapshot_and_no_new_event(self):
        payload = self.store.load("two-halls", self.ids["j18"])
        obs = next(o for o in payload["observations"] if o["unit_id"] == "J18")
        obs = {k: v for k, v in obs.items() if k not in {"contents_accepted", "acceptance_sources", "item_id"}}
        count = self.store.db.execute("SELECT COUNT(*) FROM events").fetchone()[0]
        one = self.store.observe("two-halls", self.ids["b_only"], obs)
        two = self.store.observe("two-halls", one["snapshot"], obs)
        self.assertEqual(one["snapshot"], self.ids["j18"])
        self.assertEqual(one["snapshot"], two["snapshot"])
        self.assertEqual(count, self.store.db.execute("SELECT COUNT(*) FROM events").fetchone()[0])

    def test_conflicting_event_id_rolls_back_import(self):
        path = self.bundle()
        photo = path / "observations.csv"
        photo.write_text(photo.read_text(encoding="utf-8-sig").replace("J17,G1", "J17,R9"))
        before = self.store.db.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        with self.assertRaisesRegex(ProjectError, "already has different content"):
            self.store.import_csv("two-halls", path)
        self.assertEqual(before, self.store.db.execute("SELECT COUNT(*) FROM sources").fetchone()[0])

    def test_missing_source_does_not_save_a_snapshot(self):
        payload = self.store.load("two-halls", self.ids["b_only"])
        payload["observations"][0]["source"] = "missing"
        with self.assertRaises(ProjectError):
            self.store.save("two-halls", payload)

    def test_change_explains_reservations_and_keeps_old_snapshot(self):
        old = self.store.load("two-halls", self.ids["j18"])
        result = self.store.compare("two-halls", self.ids["j18"], self.ids["reserved_b"])
        self.assertIn("reservations changed", result["reason"])
        self.assertEqual(old, self.store.load("two-halls", self.ids["j18"]))
        self.assertTrue(result["cited_sources"])

    def test_crop_archives_bytes_and_unknown_label_requests_check(self):
        crop = self.root / "crop.bin"
        crop.write_bytes(b"synthetic test asset, not a photo")
        reading = {"event_id": "unknown-1", "unit_id": None, "station": "R2", "time": 5,
                   "evidence_quality": "unreadable", "image_hash": hashlib.sha256(crop.read_bytes()).hexdigest()}
        obs = self.store.register_observation("two-halls", reading, crop)
        result = self.store.observe("two-halls", self.ids["b_only"], obs)
        crop.unlink()
        source = self.store.resolve("two-halls", obs["source"])
        self.assertTrue(self.store.resolve("two-halls", source["asset_ref"])["content_base64"])
        self.assertTrue(result["review_requests"])
        self.assertNotIn(None, result["eligible_units"])

    def test_forged_observation_cannot_reuse_an_unrelated_source(self):
        payload = self.store.load("two-halls", self.ids["b_only"])
        obs = {k: v for k, v in payload["observations"][0].items()
               if k not in {"contents_accepted", "acceptance_sources", "item_id"}}
        obs["unit_id"] = "J19"
        with self.assertRaisesRegex(ProjectError, "does not match"):
            self.store.observe("two-halls", self.ids["b_only"], obs)

    def test_bad_csv_and_incomplete_schedule_fail(self):
        path = self.bundle()
        (path / "schedule.csv").write_text("hall,priority,effective_time\nA,1,0\n")
        with self.assertRaisesRegex(ValueError, "every hall"):
            self.store.import_csv("bad", path)
        (path / "schedule.csv").write_text("hall,priority\nA,1\n")
        with self.assertRaisesRegex(ValueError, "missing columns"):
            self.store.import_csv("bad", path)

    def test_source_lookup_cannot_cross_projects(self):
        out = self.store.assess("two-halls", self.ids["b_only"])
        with self.assertRaises(ProjectError):
            self.store.resolve("other", out["source_references"][0])

    def test_requested_package_cannot_borrow_another_packages_reserved_unit(self):
        out = self.store.assess("two-halls", self.ids["reserved_b"], ["A"])
        self.assertEqual(set(out["halls"]), {"A"})
        self.assertEqual(out["proposal"]["promised_halls"], [])
        with self.assertRaises(ProjectError):
            self.store.assess("two-halls", self.ids["reserved_b"], ["missing"])

    def test_reimport_cannot_silently_drop_a_confirmed_reservation(self):
        path = self.bundle()
        (path / "reservations.csv").write_text("unit_id,hall,effective_time\n")
        with self.assertRaisesRegex(ProjectError, "cannot disappear"):
            self.store.import_csv("two-halls", path)

    def test_reimport_cannot_drop_an_issue_to_revive_stock(self):
        path = self.bundle()
        events = path / "events.csv"
        events.write_text("event_id,type,unit_id,time,hall\nissue-j17,issued,J17,9,\n")
        snap = self.store.import_csv("two-halls", path)
        self.assertNotIn("J17", self.store.assess("two-halls", snap)["eligible_units"])
        events.write_text("event_id,type,unit_id,time,hall\n")
        with self.assertRaisesRegex(ProjectError, "Retain the stock event history"):
            self.store.import_csv("two-halls", path)

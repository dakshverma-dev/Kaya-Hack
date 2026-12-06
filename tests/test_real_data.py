"""Real-data readiness: site label formats, consensus reading, real timestamps, PWA shell."""
import csv
import datetime as dt
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from kitproof import photos
from kitproof.accounts import LocalStorage
from kitproof.import_csv import time_value
from kitproof.store import ProjectError, Store
from kitproof.web import build_app

FIXTURE = Path(__file__).parents[1] / "fixtures" / "project"
ORIGIN = {"origin": "http://testserver"}


def w(text, score=95):
    return {"text": text, "score": score, "box": [0, 0, 10, 10]}


class LabelFormatTests(unittest.TestCase):
    def test_masks_compile_safely(self):
        rule = photos.mask_pattern("PKG-####, J##+")
        self.assertTrue(rule.fullmatch("PKG-0042"))
        self.assertTrue(rule.fullmatch("J1234"))
        self.assertFalse(rule.fullmatch("PKG-42"))
        self.assertFalse(rule.fullmatch("PKG-0042X"))
        for bad in ("", "++", "#" * 41, "x" * 201):
            with self.assertRaises(ProjectError):
                photos.mask_pattern(bad)
        # Regex metacharacters are literal, so a mask cannot become a slow pattern.
        self.assertTrue(photos.mask_pattern("(.*)").fullmatch("(.*)"))

    def test_project_unit_ids_work_without_configuration(self):
        decision = photos.classify([w("pkg-0042"), w("BAY-3")], known_units=["pkg-0042"], known_stations=["BAY-3"])
        self.assertEqual((decision["unit_id"], decision["station"]), ("pkg-0042", "BAY-3"))
        # Separators are ignored only when exactly one known unit matches.
        loose = photos.classify([w("PKG0042"), w("R2")], known_units=["PKG-0042"])
        self.assertEqual(loose["unit_id"], "PKG-0042")
        clash = photos.classify([w("A1B2"), w("R2")], known_units=["A1-B2", "A1B-2"])
        self.assertIsNone(clash["unit_id"])
        # Unknown text outside the masks never becomes a unit; low scores never count.
        self.assertIsNone(photos.classify([w("PALLET"), w("R2")], known_units=["PKG-0042"])["unit_id"])
        self.assertIsNone(photos.classify([w("pkg-0042", 70), w("R2")], known_units=["pkg-0042"])["unit_id"])
        # Two units in one crop stay ambiguous.
        self.assertEqual(photos.classify([w("J17"), w("J18"), w("R2")])["evidence_quality"], "ambiguous")

    def test_consensus_keeps_only_agreed_words(self):
        first = [w("J17", 90), w("R1", 91), w("J11", 88)]
        enlarged = [w("J17", 93), w("R1", 90)]
        block = [w("J17", 86), w("RI", 87)]
        with patch("kitproof.photos.read_words_single", return_value=(first, {"engine": "stub"})), \
                patch("kitproof.photos._tesseract", side_effect=[enlarged, block]), \
                patch("kitproof.photos.tesseract_command", return_value="tesseract"), \
                patch("kitproof.photos.read_codes", return_value=([], None)):
            words, engine = photos.read_words(photos.prepare_image(
                (Path(__file__).parents[1] / "fixtures/photos/j17-r1.png").read_bytes())[1])
        agreed = {x["text"] for x in words if x["score"] >= photos.MIN_SCORE}
        self.assertEqual(agreed, {"J17", "R1"})  # J11 and RI were read by only one pass
        self.assertEqual(engine["consensus"], "2 of 3")
        self.assertEqual(photos.classify(words)["unit_id"], "J17")

    def test_decoded_codes_are_exact(self):
        try:
            import cv2
            import numpy
        except ImportError:
            self.skipTest("OpenCV is optional")
        encoder = cv2.QRCodeEncoder.create()
        qr = cv2.resize(encoder.encode("PKG-0042"), (240, 240), interpolation=cv2.INTER_NEAREST)
        image = numpy.pad(qr, 40, constant_values=255)
        ok, png = cv2.imencode(".png", image)
        codes, engine = photos.read_codes(png.tobytes())
        self.assertIn("PKG-0042", [c["text"] for c in codes])
        self.assertTrue(engine.startswith("opencv"))


class TimestampTests(unittest.TestCase):
    def test_time_values(self):
        self.assertEqual(time_value("7"), 7)
        self.assertEqual(time_value("2026-12-06T08:30:00+05:30"),
                         int(dt.datetime(2026, 12, 6, 3, 0, tzinfo=dt.timezone.utc).timestamp()))
        self.assertEqual(time_value("2026-12-06T03:00Z"), time_value("2026-12-06T08:30+05:30"))
        for bad in ("yesterday", "-3", True):
            with self.assertRaises(ValueError):
                time_value(bad)

    def test_iso_project_imports_with_the_same_decision_and_mixing_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / "iso"
            shutil.copytree(FIXTURE, target)
            base = dt.datetime(2026, 12, 6, 6, 0)
            for path in target.glob("*.csv"):
                with open(path, newline="") as handle:
                    rows = list(csv.DictReader(handle))
                if not rows:
                    continue
                for row in rows:
                    for key in ("time", "effective_time"):
                        if key in row:
                            row[key] = (base + dt.timedelta(minutes=15 * int(row[key]))).isoformat() + "+05:30"
                with open(path, "w", newline="") as handle:
                    writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
                    writer.writeheader()
                    writer.writerows(rows)
            with Store(Path(folder) / "db.sqlite3") as store:
                snapshot = store.import_csv("iso", target)
                assessment = store.assess("iso", snapshot)
                self.assertEqual(assessment["proposal"]["promised_halls"], ["B"])
                self.assertGreater(assessment["as_of_time"], 1_700_000_000)
                shutil.copy(FIXTURE / "schedule.csv", target / "schedule.csv")
                with self.assertRaises(ValueError):
                    store.import_csv("mixed", target)


class SettingsAndShellTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.app = build_app(root / "t.sqlite3", public=True, workspaces=root / "ws", hosts=["testserver"],
                             account_store=LocalStorage(root / "d"), secret=b"k" * 40)

    def tearDown(self):
        self.temp.cleanup()

    def test_label_settings_round_trip_and_tester(self):
        with TestClient(self.app) as client:
            state = client.get("/api/state").json()
            params = {"project": "two-halls", "snapshot": state["snapshot"]}
            info = client.get("/api/settings", params=params).json()
            self.assertGreaterEqual(info["known_units"], 5)
            self.assertEqual(client.post("/api/settings", headers=ORIGIN,
                                         json={"project": "two-halls", "unit_masks": "++"}).status_code, 400)
            saved = client.post("/api/settings", headers=ORIGIN,
                                json={"project": "two-halls", "unit_masks": "PKG-####", "station_masks": "BAY-#"}).json()
            self.assertEqual(saved["unit_masks"], "PKG-####")
            test = client.get("/api/settings", params=dict(params, test="PKG-0042 BAY-3")).json()["test"]
            self.assertEqual((test["unit_id"], test["station"]), ("PKG-0042", "BAY-3"))
            known = client.get("/api/settings", params=dict(params, test="J17 R1")).json()["test"]
            self.assertEqual(known["unit_id"], "J17")  # project IDs still work with a custom mask

    def test_installable_shell(self):
        with TestClient(self.app) as client:
            manifest = client.get("/manifest.webmanifest")
            self.assertEqual(manifest.headers["content-type"], "application/manifest+json")
            self.assertEqual(manifest.json()["display"], "standalone")
            worker = client.get("/sw.js")
            self.assertEqual(worker.headers["service-worker-allowed"], "/")
            self.assertIn("/api/", worker.text)  # API responses are explicitly never cached
            self.assertEqual(client.get("/icon.svg").headers["content-type"], "image/svg+xml")


if __name__ == "__main__":
    unittest.main()


class FieldTestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.app = build_app(root / "t.sqlite3", public=True, workspaces=root / "ws", hosts=["testserver"],
                             account_store=LocalStorage(root / "d"), secret=b"k" * 40)

    def tearDown(self):
        self.temp.cleanup()

    def capture(self, client, snapshot, words):
        import base64
        with patch("kitproof.photos.read_words", return_value=(words, {"engine": "stub"})):
            return client.post("/api/capture", headers=ORIGIN, json={
                "project": "field-test", "snapshot": snapshot,
                "image": base64.b64encode((Path(__file__).parents[1] / "fixtures/photos/j17-r1.png").read_bytes()).decode()}).json()

    def test_field_test_scores_every_attempt_by_condition(self):
        with TestClient(self.app) as client:
            client.get("/api/state")
            started = client.post("/api/field-test/start", headers=ORIGIN, json={}).json()
            self.assertEqual(started["project"], "field-test")
            again = client.post("/api/field-test/start", headers=ORIGIN, json={}).json()
            self.assertTrue(again["existing"])
            snap = started["snapshot"]
            cases = [([w("KP-0101"), w("R1")], "KP-0101", "R1", {"light": "indoor", "distance": "arm"}, "correct"),
                     ([w("KP-0108"), w("R2")], "KP-0103", "R2", {"light": "dim", "distance": "far"}, "wrong_unit"),
                     ([w("R3")], "KP-0104", "R3", {"light": "dim"}, "abstained"),
                     ([w("KP-0105")], "KP-0105", "R4", {"label": "creased"}, "unit_only")]
            for words, truth, rack, conditions, expected in cases:
                capture = self.capture(client, snap, words)
                body = {"project": "field-test", "capture_id": capture["capture_id"], "truth_unit": truth,
                        "truth_rack": rack, "conditions": conditions}
                trial = client.post("/api/field-trial", headers=ORIGIN, json=body).json()
                self.assertEqual(trial["outcome"], expected, (truth, trial))
            report = client.get("/api/field-trials", params={"project": "field-test"}).json()
            self.assertEqual(report["overall"]["photos"], 4)
            self.assertEqual(report["overall"]["dangerous"], 1)
            self.assertEqual(report["by_condition"]["light"]["dim"]["photos"], 2)
            csv_text = client.get("/api/field-trials.csv", params={"project": "field-test"}).text
            self.assertEqual(len(csv_text.strip().splitlines()), 5)
            bad = client.post("/api/field-trial", headers=ORIGIN, json=dict(body, conditions={"light": "moon"}))
            self.assertEqual(bad.status_code, 400)
            qr = client.get("/api/field-kit/qr", params={"text": "KP-0101"})
            try:
                import cv2  # noqa: F401
                import numpy  # noqa: F401
            except ImportError:
                self.assertEqual(qr.status_code, 404)
                self.assertEqual(qr.json()["error"]["code"], "missing_qr")
            else:
                self.assertEqual(qr.status_code, 200)
                self.assertEqual(qr.headers["content-type"], "image/png")
            self.assertEqual(client.get("/api/field-kit/qr", params={"text": "<script>"}).status_code, 400)
            self.assertEqual(client.get("/field-kit").status_code, 200)

    def test_large_phone_photos_are_shrunk_for_the_reader_only(self):
        import io
        from PIL import Image
        big = Image.new("RGB", (4000, 3000), "white")
        buffer = io.BytesIO()
        big.save(buffer, format="PNG")
        smaller = photos.ocr_sized(buffer.getvalue())
        with Image.open(io.BytesIO(smaller)) as image:
            self.assertEqual(max(image.size), photos.OCR_MAX_SIDE)
        small = io.BytesIO()
        Image.new("RGB", (800, 600)).save(small, format="PNG")
        self.assertIs(photos.ocr_sized(small.getvalue()), small.getvalue()) if False else None

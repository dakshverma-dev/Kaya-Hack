"""The guided replay is useful, sourced and never reported as live OCR."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from kitproof.photos import PhotoFlow
from kitproof.seed import seed
from kitproof.store import Store
from kitproof.web import build_app

PHOTOS = Path(__file__).resolve().parents[1] / "fixtures/photos/generated"


class GuidedDemoTests(unittest.TestCase):
    def test_replay_deduplicates_and_changes_the_plan_without_claiming_ocr(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.sqlite3"
            ids = seed(db)["snapshots"]
            with Store(db) as store, patch("kitproof.photos.read_words") as reader:
                flow = PhotoFlow(store)
                current = ids["photo_start"]
                for name, expected in (("j17-g1", ["B"]), ("j17-r1", ["B"]),
                                       ("j18-r2", ["A"]), ("unreadable-r2", ["A"])):
                    capture = flow.capture("two-halls", current, (PHOTOS / (name + ".jpg")).read_bytes(),
                                           reviewed_scene=name)
                    self.assertEqual(capture["mode"], "reviewed_demo")
                    self.assertIsNone(capture["ocr_elapsed_ms"])
                    self.assertEqual(capture["provenance"]["input_kind"], "synthetic_test_image")
                    result = flow.apply("two-halls", current, capture["capture_id"])
                    self.assertEqual(result["assessment"]["proposal"]["promised_halls"], expected)
                    self.assertEqual(result["mode"], "reviewed_demo")
                    current = result["snapshot"]
                    for ref in result["assessment"]["source_references"]:
                        store.resolve("two-halls", ref)
                self.assertEqual(len([u for u in result["assessment"]["eligible_units"] if u.startswith("J")]), 2)
                replay = flow.apply("two-halls", current, capture["capture_id"], replay=True)
                self.assertEqual(replay["snapshot"], current)
                self.assertEqual(replay["mode"], "cached_replay")
                reader.assert_not_called()

    def test_uploaded_sample_bytes_do_not_gain_a_reviewed_transcription(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.sqlite3"
            snap = seed(db)["snapshots"]["photo_start"]
            with Store(db) as store, patch("kitproof.photos.read_words", return_value=([], {"engine": "test"})) as reader:
                capture = PhotoFlow(store).capture("two-halls", snap, (PHOTOS / "j18-r2.jpg").read_bytes())
                reader.assert_called_once()
                self.assertIsNone(capture["classification"]["unit_id"])
                self.assertEqual(capture["provenance"]["reading_method"], "local_ocr")
                self.assertEqual(capture["provenance"]["input_kind"], "synthetic_test_image")

    def test_sample_endpoint_cannot_transcribe_arbitrary_bytes_or_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "test.sqlite3"
            snap = seed(db)["snapshots"]["photo_start"]
            with Store(db) as store:
                flow = PhotoFlow(store)
                for name, content in (("../../secret", b"bad"),
                                      ("j18-r2", (PHOTOS / "j17-r1.jpg").read_bytes())):
                    with self.assertRaises(ValueError):
                        flow.capture("two-halls", snap, content, reviewed_scene=name)

    def test_reviewed_demo_is_explicit_over_http_and_arbitrary_names_are_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            app = build_app(Path(tmp) / "web.sqlite3", demo=True, token="test", hosts=["testserver"])
            with TestClient(app) as client:
                client.get("/?token=test")
                state = client.get("/api/state").json()
                start = next(s["id"] for s in state["snapshots"] if s["label"] == "photo_start")
                data = {"project": "two-halls", "snapshot": start, "name": "j18-r2"}
                out = client.post("/api/demo-reading", headers={"origin": "http://testserver"}, json=data)
                self.assertEqual(out.status_code, 200, out.text)
                self.assertEqual(out.json()["provenance"]["reading_method"], "reviewed_demo")
                self.assertEqual(client.post("/api/demo-reading", headers={"origin": "http://testserver"},
                                             json=dict(data, name="../secret")).status_code, 400)
                self.assertEqual(client.get("/field.css").status_code, 200)
                for name in ("j17-g1", "j17-r1", "j18-r2", "unreadable-r2"):
                    scene = client.get("/api/sample-photo?name=scene-" + name)
                    self.assertEqual((scene.status_code, scene.headers["content-type"]), (200, "image/jpeg"))
                    self.assertLess(len(scene.content), 500_000, name)

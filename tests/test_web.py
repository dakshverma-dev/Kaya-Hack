import base64
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from kitproof.web import build_app


class WebBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = build_app(Path(self.temp.name) / "project.sqlite3", token="test-pair", demo=True, hosts=["testserver"])
        self.client = TestClient(self.app)

    def tearDown(self):
        self.client.close()
        self.temp.cleanup()

    def pair(self):
        response = self.client.get("/?token=test-pair")
        self.assertEqual(response.status_code, 200)
        return self.client.get("/api/state").json()

    def test_pairing_and_same_origin_are_required(self):
        self.assertEqual(self.client.get("/api/state").status_code, 401)
        self.assertEqual(self.client.get("/?token=wrong").status_code, 401)
        self.pair()
        for origin in (None, "https://unrelated.example"):
            headers = {"origin": origin} if origin else {}
            self.assertEqual(self.client.post("/api/observe", json={}, headers=headers).status_code, 403)
        self.assertEqual(self.client.get("/api/state", headers={"host": "unrelated.example"}).status_code, 400)

    def test_paired_pages_and_headers(self):
        state = self.pair()
        self.assertEqual(state["assessment"]["proposal"]["promised_halls"], ["B"])
        for path in ("/", "/capture", "/print", "/labels", "/app.js", "/app.css"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.headers["cache-control"], "no-store")
                self.assertIn("frame-ancestors 'none'", response.headers["content-security-policy"])

    def test_upload_preview_apply_source_and_replay(self):
        state = self.pair()
        data = {"project": state["project"], "snapshot": state["snapshot"],
                "image": base64.b64encode((Path(__file__).parents[1] / "fixtures/photos/j18-r2.png").read_bytes()).decode()}
        words = [{"text": text, "score": 99, "box": [10, 10, 100, 50]} for text in ("J18", "R2")]
        with patch("kitproof.photos.read_words", return_value=(words, {"engine": "test stub"})):
            response = self.client.post("/api/capture", json=data, headers={"origin": "http://testserver"})
        self.assertEqual(response.status_code, 200, response.text)
        capture = response.json()
        self.assertEqual(capture["provenance"]["input_kind"], "synthetic_test_image")
        self.assertEqual(self.client.get("/api/state").json()["snapshot"], state["snapshot"])
        data = {"project": state["project"], "snapshot": state["snapshot"], "capture_id": capture["capture_id"]}
        applied = self.client.post("/api/observe", json=data, headers={"origin": "http://testserver"}).json()
        self.assertEqual(applied["assessment"]["proposal"]["promised_halls"], ["A"])
        ref = capture["reading"]["source"]
        self.assertEqual(self.client.get("/api/source", params={"project": "another-project", "ref": ref}).status_code, 404)
        self.assertEqual(self.client.get("/api/asset", params={"project": state["project"], "ref": capture["crop_ref"]}).headers["content-type"], "image/png")
        data["snapshot"] = applied["snapshot"]
        replay = self.client.post("/api/replay", json=data, headers={"origin": "http://testserver"}).json()
        self.assertEqual(replay["snapshot"], applied["snapshot"])
        self.assertEqual(replay["mode"], "cached_replay")

    def test_malformed_uploads_are_rejected(self):
        state = self.pair()
        for image in ("%%%", "", base64.b64encode(b"<svg>not a photo</svg>").decode()):
            response = self.client.post("/api/capture", json={"project": state["project"], "snapshot": state["snapshot"], "image": image}, headers={"origin": "http://testserver"})
            self.assertEqual(response.status_code, 400, response.text)
        response = self.client.post("/api/capture", content="[]", headers={"origin": "http://testserver", "content-type": "application/json"})
        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()

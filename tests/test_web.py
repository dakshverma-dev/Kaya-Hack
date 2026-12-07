import base64
import io
from pathlib import Path
import tempfile
import unittest
import zipfile
from unittest.mock import patch

from starlette.testclient import TestClient

from kitproof.web import build_app, PAGE_IMAGES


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
        for path in ("/", "/capture", "/print", "/labels", "/app.js", "/app.css", "/welcome", "/welcome.css", "/welcome.js", "/studio.css",
                     *("/" + image for image in PAGE_IMAGES), "/fonts/inter-variable.woff2"):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 200)
                if not path.startswith("/fonts/"):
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

    def test_csv_import_creates_a_sourced_project_from_the_browser(self):
        self.pair()
        folder = Path(__file__).parents[1] / "fixtures/project"
        files = {p.name: p.read_text(encoding="utf-8") for p in folder.glob("*.csv")}
        response = self.client.post("/api/import", json={"project": "west-hall", "files": files}, headers={"origin": "http://testserver"})
        self.assertEqual(response.status_code, 200, response.text)
        saved = response.json()
        state = self.client.get("/api/state", params=saved).json()
        self.assertEqual(state["project"], "west-hall")
        self.assertEqual(state["assessment"]["proposal"]["promised_halls"], ["B"])
        self.assertEqual(state["records"]["requirements"]["A"], {"C": 2, "RA": 1})
        tally = state["records"]["tally"][0]
        source = self.client.get("/api/source", params={"project": "west-hall", "ref": tally["source"]}).json()
        self.assertEqual(source["row"]["unit_id"], tally["unit_id"])
        self.assertEqual(state["source_labels"][tally["source"]], "Accepted tally")

    def test_import_rejects_extra_paths_bad_csv_and_sample_replacement(self):
        self.pair()
        folder = Path(__file__).parents[1] / "fixtures/project"
        files = {p.name: p.read_text(encoding="utf-8") for p in folder.glob("*.csv")}
        for project, content in (("two-halls", files), ("bad-path", dict(files, **{"../bom.csv": "bad"})),
                                 ("bad-csv", dict(files, **{"bom.csv": "wrong,headers\n"}))):
            response = self.client.post("/api/import", json={"project": project, "files": content}, headers={"origin": "http://testserver"})
            self.assertEqual(response.status_code, 400, response.text)
        self.assertEqual(self.client.get("/api/state").json()["projects"], ["two-halls"])
        self.assertEqual(self.client.post("/api/import", json={}).status_code, 403)

    def test_blank_templates_and_whitelisted_sample_images(self):
        self.pair()
        response = self.client.get("/api/records-template")
        self.assertEqual(response.status_code, 200)
        with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
            self.assertEqual(len([name for name in archive.namelist() if name.endswith(".csv")]), 7)
            self.assertEqual(len(archive.read("observations.csv").decode().splitlines()), 1)
        self.assertEqual(self.client.get("/api/sample-photo", params={"name": "j17-r1"}).headers["content-type"], "image/png")
        self.assertEqual(self.client.get("/api/sample-photo", params={"name": "../../secret"}).status_code, 404)
        self.assertEqual(self.client.get("/fonts/source-sans-3.woff2").headers["content-type"], "font/woff2")


if __name__ == "__main__":
    unittest.main()

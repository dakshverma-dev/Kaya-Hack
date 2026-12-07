"""Hosted demonstration mode and the planning endpoints added for it."""
import base64
import io
from pathlib import Path
import tempfile
import unittest
import zipfile
import hashlib
import csv
from unittest.mock import patch

from starlette.testclient import TestClient

from kitproof.web import build_app, PAGE_IMAGES

ORIGIN = {"origin": "http://testserver"}
PHOTO = Path(__file__).parents[1] / "fixtures/photos/j18-r2.png"


class PublicDemoTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = build_app(Path(self.temp.name) / "template.sqlite3", public=True,
                             workspaces=Path(self.temp.name) / "ws", hosts=["testserver"])

    def tearDown(self):
        self.temp.cleanup()

    def visitor(self):
        return TestClient(self.app)

    def add_j18(self, client):
        state = client.get("/api/state").json()
        words = [{"text": t, "score": 99, "box": [1, 1, 50, 20]} for t in ("J18", "R2")]
        with patch("kitproof.photos.read_words", return_value=(words, {"engine": "test stub"})):
            capture = client.post("/api/capture", headers=ORIGIN, json={
                "project": state["project"], "snapshot": state["snapshot"],
                "image": base64.b64encode(PHOTO.read_bytes()).decode()}).json()
        return client.post("/api/observe", headers=ORIGIN, json={
            "project": state["project"], "snapshot": state["snapshot"], "capture_id": capture["capture_id"]}).json()

    def test_no_pairing_link_needed_and_visitors_are_isolated(self):
        with self.visitor() as first, self.visitor() as second:
            state = first.get("/api/state").json()
            self.assertTrue(state["public_demo"])
            self.assertEqual(state["assessment"]["proposal"]["promised_halls"], ["B"])
            applied = self.add_j18(first)
            self.assertEqual(applied["assessment"]["proposal"]["promised_halls"], ["A"])
            # The other visitor's sample is untouched.
            other = second.get("/api/state").json()
            self.assertEqual(len(other["snapshots"]), len(state["snapshots"]))
            self.assertEqual(other["captures"], [])
            self.assertEqual(len(list((Path(self.temp.name) / "ws").glob("*.sqlite3"))), 2)

    def test_landing_files_can_be_cached_and_carry_no_visitor_cookie(self):
        files = ("/welcome", "/welcome.css", "/welcome.js", "/icon.svg", *("/" + name for name in PAGE_IMAGES))
        for url in files:
            with self.subTest(url=url), self.visitor() as client:
                response = client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertNotIn("set-cookie", response.headers)
                self.assertTrue(response.headers["cache-control"].startswith("public, "))
                self.assertIn("s-maxage=", response.headers["cache-control"])
                self.assertIn("default-src 'self'", response.headers["content-security-policy"])
        with self.visitor() as client:
            for url in ("/", "/api/state"):
                with self.subTest(url=url):
                    self.assertEqual(client.get(url).headers["cache-control"], "no-store")

    def test_reset_restores_the_sample(self):
        with self.visitor() as client:
            before = client.get("/api/state").json()
            self.add_j18(client)
            self.assertGreater(len(client.get("/api/state").json()["snapshots"]), len(before["snapshots"]))
            self.assertEqual(client.post("/api/reset", headers=ORIGIN, json={}).status_code, 200)
            after = client.get("/api/state").json()
            self.assertEqual(len(after["snapshots"]), len(before["snapshots"]))
            self.assertEqual(after["captures"], [])
            self.assertEqual(client.post("/api/reset", json={}).status_code, 403)

    def test_forged_workspace_cookie_is_replaced(self):
        with self.visitor() as client:
            client.cookies.set("kitproof_workspace", "../../etc/passwd")
            response = client.get("/api/state")
            self.assertEqual(response.status_code, 200)
            self.assertNotIn("passwd", response.cookies.get("kitproof_workspace", ""))
            self.assertFalse((Path(self.temp.name) / "etc").exists())

    def test_simulation_timeline_and_audit_pack(self):
        with self.visitor() as client:
            state = client.get("/api/state").json()
            params = {"project": state["project"], "snapshot": state["snapshot"]}
            sim = client.get("/api/simulate", params=dict(params, unit="J18")).json()
            self.assertEqual(sim["after"]["promised_halls"], ["A"])
            self.assertTrue(sim["would_change_plan"])
            self.assertEqual(sim["mode"], "hypothetical")
            # Simulating saves nothing.
            self.assertEqual(client.get("/api/state").json()["snapshots"], state["snapshots"])
            self.assertEqual(client.get("/api/simulate", params=dict(params, unit="J99")).status_code, 400)

            timeline = client.get("/api/timeline", params={"project": state["project"]}).json()
            self.assertEqual(len(timeline["entries"]), len(state["snapshots"]))
            self.assertIn(["A"], [e["promised_halls"] for e in timeline["entries"]])

            response = client.get("/api/audit-pack", params=params)
            self.assertEqual(response.status_code, 200)
            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                manifest = list(csv.DictReader(io.StringIO(archive.read("manifest.csv").decode())))
                self.assertTrue(manifest)
                for row in manifest:
                    self.assertEqual(hashlib.sha256(archive.read(row["path"])).hexdigest(), row["sha256"])
                picks = archive.read("pick-list.csv").decode()
                self.assertIn("J17", picks)
                self.assertIn("VERIFY.txt", archive.namelist())

    def test_timeline_links_a_reading_to_the_plan_it_changed(self):
        with self.visitor() as client:
            base = client.get("/api/state").json()["snapshot"]
            applied = self.add_j18(client)
            entries = client.get("/api/timeline", params={"project": "two-halls"}).json()["entries"]
            latest = next(e for e in entries if e["snapshot"] == applied["snapshot"])
            self.assertEqual(latest["parent"], base)
            self.assertEqual(latest["origin"], "photo_reading")
            self.assertTrue(all(e["parent"] is None for e in entries if e is not latest))

    def test_unexpected_input_types_answer_with_json(self):
        with self.visitor() as client:
            state = client.get("/api/state").json()
            response = client.post("/api/capture", headers=ORIGIN, json={
                "project": state["project"], "snapshot": state["snapshot"],
                "image": base64.b64encode(PHOTO.read_bytes()).decode(), "input_kind": ["x"]})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.json()["error"]["code"], "invalid_input_kind")

    def test_import_rejects_unsafe_project_names(self):
        folder = Path(__file__).parents[1] / "fixtures/project"
        files = {p.name: p.read_text(encoding="utf-8") for p in folder.glob("*.csv")}
        with self.visitor() as client:
            for name in ("<script>", "../x", " leading-space"):
                response = client.post("/api/import", headers=ORIGIN, json={"project": name, "files": files})
                self.assertEqual(response.status_code, 400, name)
            self.assertEqual(client.post("/api/import", headers=ORIGIN,
                                         json={"project": "West hall 2", "files": files}).status_code, 200)

    def test_photo_reads_are_rate_limited_per_visitor(self):
        with self.visitor() as client, patch("kitproof.web.OCR_PER_MINUTE", 2):
            state = client.get("/api/state").json()
            body = {"project": state["project"], "snapshot": state["snapshot"], "image": "%%%"}
            codes = [client.post("/api/capture", headers=ORIGIN, json=body).status_code for _ in range(3)]
            self.assertEqual(codes, [400, 400, 429])

    def test_fonts_are_whitelisted_and_cacheable(self):
        with self.visitor() as client:
            ok = client.get("/fonts/playfair-display-latin-600-normal.woff2")
            self.assertEqual(ok.status_code, 200)
            self.assertIn("immutable", ok.headers["cache-control"])
            self.assertEqual(client.get("/fonts/..%2Fapp.js").status_code, 404)


if __name__ == "__main__":
    unittest.main()


class GuestDurabilityTests(unittest.TestCase):
    """A guest's next request may reach another server instance; their work must be there."""

    def test_guest_work_survives_a_different_instance(self):
        from kitproof.accounts import LocalStorage
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            storage = LocalStorage(root / "durable")

            def instance(name):
                return build_app(root / name / "t.sqlite3", public=True, workspaces=root / name / "ws",
                                 hosts=["testserver"], account_store=storage, secret=b"k" * 40)
            files = {p.name: p.read_text(encoding="utf-8") for p in (Path(__file__).parents[1] / "fixtures/project").glob("*.csv")}
            with TestClient(instance("a")) as first:
                first.get("/api/state")
                saved = first.post("/api/import", headers=ORIGIN, json={"project": "site-1", "files": files}).json()
                cookie = first.cookies.get("kitproof_workspace")
            with TestClient(instance("b")) as second:
                second.cookies.set("kitproof_workspace", cookie)
                state = second.get("/api/state", params={"project": "site-1", "snapshot": saved["snapshot"]})
                self.assertEqual(state.status_code, 200, state.text)
                self.assertIn("site-1", state.json()["projects"])

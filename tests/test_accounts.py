"""Accounts, sessions, durable workspaces and the Hugging Face model features."""
import base64
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from starlette.testclient import TestClient

from kitproof import assistant
from kitproof.accounts import AccountError, Accounts, LocalStorage, hash_password, verify_password
from kitproof.web import build_app

ORIGIN = {"origin": "http://testserver"}
PHOTO = Path(__file__).parents[1] / "fixtures/photos/j18-r2.png"
SECRET = b"s" * 48
PASSWORD = "Quarry-Ledger-42"


class AccountTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.storage = LocalStorage(self.root / "durable")

    def tearDown(self):
        self.temp.cleanup()

    def app(self, name="a"):
        """One app per 'instance': separate local disk, shared durable storage."""
        return build_app(self.root / name / "template.sqlite3", public=True, workspaces=self.root / name / "ws",
                         hosts=["testserver"], account_store=self.storage, secret=SECRET)

    def signup(self, client, email="store@example.com"):
        return client.post("/api/auth/signup", headers=ORIGIN,
                           json={"email": email, "password": PASSWORD, "name": "Asha"})

    def add_j18(self, client):
        state = client.get("/api/state").json()
        words = [{"text": t, "score": 99, "box": [1, 1, 40, 20]} for t in ("J18", "R2")]
        with patch("kitproof.photos.read_words", return_value=(words, {"engine": "stub"})):
            capture = client.post("/api/capture", headers=ORIGIN, json={
                "project": state["project"], "snapshot": state["snapshot"],
                "image": base64.b64encode(PHOTO.read_bytes()).decode()}).json()
        return client.post("/api/observe", headers=ORIGIN, json={
            "project": state["project"], "snapshot": state["snapshot"], "capture_id": capture["capture_id"]}).json()

    def test_password_hashing(self):
        stored = hash_password(PASSWORD)
        self.assertTrue(stored.startswith("scrypt$"))
        self.assertNotIn(PASSWORD, stored)
        self.assertTrue(verify_password(PASSWORD, stored))
        self.assertFalse(verify_password(PASSWORD + "x", stored))
        self.assertFalse(verify_password(PASSWORD, "garbage"))

    def test_signup_keeps_guest_work_and_survives_another_instance(self):
        with TestClient(self.app("a")) as client:
            self.add_j18(client)
            guest = client.get("/api/state").json()
            response = self.signup(client)
            self.assertEqual(response.status_code, 200, response.text)
            self.assertIn("kitproof_session", response.cookies)
            state = client.get("/api/state").json()
            self.assertEqual(state["account"]["email"], "store@example.com")
            self.assertEqual(len(state["snapshots"]), len(guest["snapshots"]))
            self.assertEqual(len(state["captures"]), 1)
        # A different server instance with an empty disk sees the same saved workspace.
        with TestClient(self.app("b")) as other:
            login = other.post("/api/auth/login", headers=ORIGIN,
                               json={"email": "STORE@example.com ", "password": PASSWORD})
            self.assertEqual(login.status_code, 200, login.text)
            state = other.get("/api/state").json()
            self.assertEqual(len(state["captures"]), 1)
            # A new reading on instance B is visible back on a fresh instance C.
            self.assertEqual(other.post("/api/reset", headers=ORIGIN, json={}).status_code, 200)
        with TestClient(self.app("c")) as third:
            third.post("/api/auth/login", headers=ORIGIN, json={"email": "store@example.com", "password": PASSWORD})
            self.assertEqual(third.get("/api/state").json()["captures"], [])

    def test_validation_duplicates_and_generic_errors(self):
        with TestClient(self.app()) as client:
            for body, code in (({"email": "nope", "password": PASSWORD}, "invalid_email"),
                               ({"email": "a@b.co", "password": "short"}, "weak_password"),
                               ({"email": "a@b.co", "password": "aaaaaaaaaaaa"}, "weak_password"),
                               ({"email": "a@b.co", "password": PASSWORD, "name": "<b>"}, "invalid_name")):
                response = client.post("/api/auth/signup", headers=ORIGIN, json=body)
                self.assertEqual(response.json()["error"]["code"], code)
            self.assertEqual(self.signup(client).status_code, 200)
            self.assertEqual(self.signup(client).status_code, 409)
            unknown = client.post("/api/auth/login", headers=ORIGIN, json={"email": "who@example.com", "password": PASSWORD})
            wrong = client.post("/api/auth/login", headers=ORIGIN, json={"email": "store@example.com", "password": "x" * 12})
            self.assertEqual(unknown.status_code, 401)
            self.assertEqual(unknown.json()["error"]["message"], wrong.json()["error"]["message"])

    def test_lockout_after_repeated_failures(self):
        with TestClient(self.app()) as client:
            self.signup(client)
            client.post("/api/auth/logout", headers=ORIGIN, json={})
            for _ in range(5):
                client.post("/api/auth/login", headers=ORIGIN, json={"email": "store@example.com", "password": "wrong-password-1"})
            locked = client.post("/api/auth/login", headers=ORIGIN, json={"email": "store@example.com", "password": PASSWORD})
            self.assertEqual(locked.status_code, 429)
            self.assertEqual(locked.json()["error"]["code"], "locked")

    def test_tampered_and_revoked_sessions_are_rejected(self):
        with TestClient(self.app()) as client:
            old = self.signup(client).cookies["kitproof_session"]
            body, signature = old.split(".")
            use_session(client, body + "." + signature[:-2] + "AA")
            self.assertIsNone(client.get("/api/state").json()["account"])
            use_session(client, old)
            changed = client.post("/api/auth/password", headers=ORIGIN,
                                  json={"current": PASSWORD, "new": "Brass-Rule-Ledger-7"})
            self.assertEqual(changed.status_code, 200, changed.text)
            fresh = changed.cookies["kitproof_session"]
            use_session(client, old)  # the old session is revoked
            self.assertIsNone(client.get("/api/state").json()["account"])
            use_session(client, fresh)
            self.assertIsNotNone(client.get("/api/state").json()["account"])
            client.post("/api/auth/logout-all", headers=ORIGIN, json={})
            use_session(client, fresh)
            self.assertIsNone(client.get("/api/state").json()["account"])

    def test_guest_cannot_borrow_an_account_workspace(self):
        with TestClient(self.app()) as owner:
            self.signup(owner)
            workspace = owner.get("/api/state").json()["account"]["workspace"]
            self.add_j18(owner)
        with TestClient(self.app()) as intruder:
            intruder.cookies.set("kitproof_workspace", workspace)
            state = intruder.get("/api/state").json()
            self.assertIsNone(state["account"])
            self.assertEqual(state["captures"], [])

    def test_delete_account_removes_record_and_workspace(self):
        with TestClient(self.app()) as client:
            self.signup(client)
            workspace = client.get("/api/state").json()["account"]["workspace"]
            self.assertEqual(client.post("/api/auth/delete", headers=ORIGIN, json={"password": "wrong-password-1"}).status_code, 401)
            self.assertEqual(client.post("/api/auth/delete", headers=ORIGIN, json={"password": PASSWORD}).status_code, 200)
            self.assertIsNone(self.storage.load(f"workspaces/{workspace}.sqlite3"))
            self.assertEqual(client.post("/api/auth/login", headers=ORIGIN,
                                         json={"email": "store@example.com", "password": PASSWORD}).status_code, 401)

    def test_storage_keys_cannot_escape(self):
        with self.assertRaises(AccountError):
            self.storage.save("../outside", b"x")


def use_session(client, value):
    """Replace every stored session cookie with exactly one value."""
    for cookie in list(client.cookies.jar):
        if cookie.name == "kitproof_session":
            client.cookies.jar.clear(cookie.domain, cookie.path, cookie.name)
    client.cookies.set("kitproof_session", value)


def fake_router(reply):
    calls = []

    def send(payload, timeout):
        calls.append(payload)
        return {"model": payload["model"], "choices": [{"message": {"content": reply(payload)}}]}
    send.calls = calls
    return send


class AssistantTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.app = build_app(Path(self.temp.name) / "t.sqlite3", public=True, workspaces=Path(self.temp.name) / "ws",
                             hosts=["testserver"], account_store=LocalStorage(Path(self.temp.name) / "d"), secret=SECRET)

    def tearDown(self):
        self.temp.cleanup()

    def test_features_report_when_not_connected(self):
        with patch.dict(os.environ, {"HF_TOKEN": ""}), TestClient(self.app) as client:
            state = client.get("/api/state").json()
            self.assertFalse(state["ai"]["connected"])
            response = client.post("/api/ai/briefing", headers=ORIGIN,
                                   json={"project": state["project"], "snapshot": state["snapshot"]})
            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json()["error"]["code"], "ai_not_connected")

    def test_briefing_is_grounded_and_unknown_units_are_flagged(self):
        router = fake_router(lambda p: "Ready: Crew B, pick [J17] at R1 and [RB1]. Next check: find [J18]. Also [J99].")
        with patch.dict(os.environ, {"HF_TOKEN": "hf_test"}), patch("kitproof.assistant._post", router), \
                TestClient(self.app) as client:
            state = client.get("/api/state").json()
            body = {"project": state["project"], "snapshot": state["snapshot"]}
            result = client.post("/api/ai/briefing", headers=ORIGIN, json=body).json()
            self.assertEqual(result["verified_units"], ["J17", "RB1", "J18"])
            self.assertEqual(result["unknown_units"], ["J99"])
            self.assertFalse(result["grounded"])
            facts = json.loads(router.calls[0]["messages"][1]["content"].split("FACTS:\n", 1)[1])
            self.assertEqual(facts["crews_with_complete_kit"], ["B"])
            self.assertIn("A delivery note alone never makes stock usable", facts["rules"])
            self.assertTrue(client.post("/api/ai/briefing", headers=ORIGIN, json=body).json()["cached"])
            answer = client.post("/api/ai/ask", headers=ORIGIN, json=dict(body, question="Why is Crew A not ready?")).json()
            self.assertEqual(answer["question"], "Why is Crew A not ready?")
            self.assertEqual(client.post("/api/ai/ask", headers=ORIGIN, json=dict(body, question=" ")).status_code, 400)

    def test_cross_check_agrees_disagrees_and_never_changes_the_plan(self):
        with patch.dict(os.environ, {"HF_TOKEN": "hf_test"}), TestClient(self.app) as client:
            state = client.get("/api/state").json()
            words = [{"text": t, "score": 99, "box": [1, 1, 40, 20]} for t in ("J18", "R2")]
            with patch("kitproof.photos.read_words", return_value=(words, {"engine": "stub"})):
                capture = client.post("/api/capture", headers=ORIGIN, json={
                    "project": state["project"], "snapshot": state["snapshot"],
                    "image": base64.b64encode(PHOTO.read_bytes()).decode()}).json()
            body = {"project": state["project"], "capture_id": capture["capture_id"]}
            for reply, verdict in (('{"unit": "J18", "rack": "R2", "notes": "clear"}', "agree"),
                                   ('Sure! {"unit": "J16", "rack": "R2"}', "disagree"),
                                   ("I cannot tell", "model_unclear")):
                router = fake_router(lambda p, r=reply: r)
                with patch("kitproof.assistant._post", router):
                    result = client.post("/api/ai/crosscheck", headers=ORIGIN, json=body).json()
                self.assertEqual(result["verdict"], verdict)
                self.assertFalse(result["changes_plan"])
                image = router.calls[0]["messages"][0]["content"][1]["image_url"]["url"]
                self.assertTrue(image.startswith("data:image/png;base64,"))
            self.assertEqual(client.get("/api/state").json()["snapshot"], state["snapshot"])

    def test_model_fallback_and_auth_errors(self):
        import urllib.error

        attempts = []

        def flaky(payload, timeout):
            attempts.append(payload["model"])
            if len(attempts) == 1:
                raise urllib.error.HTTPError("u", 400, "not served", {}, None)
            return {"choices": [{"message": {"content": "<think>hidden</think>Fine [J17]"}}]}
        with patch.dict(os.environ, {"HF_TOKEN": "hf_test", "HF_TEXT_MODEL": "a/one,b/two"}):
            text, model = assistant.chat("text", [{"role": "user", "content": "x"}], transport=flaky)
            self.assertEqual((text, model), ("Fine [J17]", "b/two"))

            def denied(payload, timeout):
                raise urllib.error.HTTPError("u", 401, "no", {}, None)
            with self.assertRaises(assistant.AssistantError) as caught:
                assistant.chat("text", [], transport=denied)
            self.assertEqual(caught.exception.code, "ai_unauthorised")


if __name__ == "__main__":
    unittest.main()


class SecretTests(unittest.TestCase):
    def test_signing_key_sources(self):
        from kitproof.accounts import secret_from_env
        with tempfile.TemporaryDirectory() as folder:
            with patch.dict(os.environ, {"KITPROOF_SECRET_KEY": "", "BLOB_READ_WRITE_TOKEN": "vercel_blob_rw_abc"}):
                os.environ.pop("KITPROOF_SECRET_KEY")
                first, second = secret_from_env(folder), secret_from_env(folder + "/other")
                self.assertEqual(first, second)  # shared by every instance
                self.assertNotIn(b"vercel_blob_rw_abc", first)
            with patch.dict(os.environ, {"KITPROOF_SECRET_KEY": "short"}):
                with self.assertRaises(AccountError):
                    secret_from_env(folder)

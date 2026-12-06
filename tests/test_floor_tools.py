"""Floor events, the storekeeper check queue, reconciliation, priority what-if, accuracy and MCP."""
import json
from pathlib import Path
import tempfile
import unittest

from starlette.testclient import TestClient

from kitproof.accounts import LocalStorage
from kitproof.store import spreadsheet_safe
from kitproof.web import build_app

ORIGIN = {"origin": "http://testserver"}


class FloorToolTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.app = build_app(root / "t.sqlite3", public=True, workspaces=root / "ws", hosts=["testserver"],
                             account_store=LocalStorage(root / "d"), secret=b"k" * 40)

    def tearDown(self):
        self.temp.cleanup()

    def snapshots(self, client):
        state = client.get("/api/state").json()
        return state, {s["label"]: s["id"] for s in state["snapshots"]}

    def test_floor_event_changes_the_plan_with_a_cited_source(self):
        with TestClient(self.app) as client:
            _, ids = self.snapshots(client)
            body = {"project": "two-halls", "snapshot": ids["j18"], "type": "issued", "unit_id": "J18",
                    "note": "taken by mistake"}
            result = client.post("/api/event", headers=ORIGIN, json=body).json()
            self.assertEqual(result["assessment"]["proposal"]["promised_halls"], ["B"])
            source = client.get("/api/source", params={"project": "two-halls", "ref": result["source"]}).json()
            self.assertEqual(source["kind"], "operator_event")
            self.assertEqual(source["row"]["note"], "taken by mistake")
            self.assertEqual(client.get("/api/state").json()["snapshots"][0]["id"], result["snapshot"])
            # A conflicting reservation is refused by the decision rules; bad inputs are rejected.
            for bad, code in (({"snapshot": ids["reserved_b"], "type": "reserved", "unit_id": "J17", "hall": "A"}, "event_conflict"),
                              ({"type": "issued", "unit_id": "J99"}, "unknown_unit"),
                              ({"type": "transferred", "unit_id": "J18", "hall": "../x"}, "invalid_station"),
                              ({"type": "deleted", "unit_id": "J18"}, "invalid_event")):
                response = client.post("/api/event", headers=ORIGIN, json=dict(body, **bad))
                self.assertEqual(response.status_code, 400, bad)
                self.assertEqual(response.json()["error"]["code"], code)

    def test_check_queue_ranks_and_records_progress_without_changing_the_plan(self):
        with TestClient(self.app) as client:
            _, ids = self.snapshots(client)
            params = {"project": "two-halls", "snapshot": ids["photo_start"]}
            checks = client.get("/api/checks", params=params).json()["checks"]
            self.assertEqual([c["unit_id"] for c in checks], ["J17", "J18", "J19"])
            self.assertTrue(all(c["would_change_plan"] for c in checks))
            saved = client.post("/api/checks/update", headers=ORIGIN, json={
                "project": "two-halls", "key": "J17", "status": "done", "assignee": "Ravi", "note": "Seen at R1"}).json()
            self.assertEqual(saved["status"], "done")
            again = client.get("/api/checks", params=params).json()["checks"][0]
            self.assertEqual((again["task"]["status"], again["task"]["assignee"]), ("done", "Ravi"))
            # Marking done records the handoff only; J17 still is not verified.
            state = client.get("/api/state", params=params).json()
            self.assertNotIn("J17", state["assessment"]["eligible_units"])
            self.assertEqual(client.post("/api/checks/update", headers=ORIGIN, json={
                "project": "two-halls", "key": "J17", "status": "approved"}).status_code, 400)
            page = client.get("/checklist", params=params)
            self.assertEqual(page.status_code, 200)

    def test_reconciliation_and_priority_what_if(self):
        with TestClient(self.app) as client:
            _, ids = self.snapshots(client)
            rec = client.get("/api/reconcile", params={"project": "two-halls", "snapshot": ids["photo_start"]}).json()
            item_c = next(r for r in rec["items"] if r["item"] == "C")
            self.assertEqual((item_c["on_delivery_note"], item_c["accepted"], item_c["verified"]), (3, 3, 0))
            kinds = {(i["kind"], i["unit_id"]) for i in rec["issues"]}
            self.assertIn(("never_sighted", "J18"), kinds)
            params = {"project": "two-halls", "snapshot": ids["j18"]}
            swapped = client.get("/api/simulate-priority", params=dict(params, order="B,A")).json()
            self.assertEqual(swapped["after"]["promised_halls"], ["B"])
            self.assertTrue(swapped["would_change_plan"])
            self.assertEqual(client.get("/api/simulate-priority", params=dict(params, order="A")).status_code, 400)

    def test_accuracy_and_system_card(self):
        with TestClient(self.app) as client:
            report = client.get("/api/evaluation").json()
            kitproof = next(s for s in report["systems"] if s["system"] == "kitproof")
            self.assertEqual(kitproof["exact"], {"num": 24, "den": 24})
            self.assertEqual(kitproof["false_ready"]["num"], 0)
            self.assertTrue(report["recorded_baselines"][0]["recorded"])
            self.assertIn("not blind", report["caveat"])
            system = client.get("/api/system").json()
            self.assertIn("simulate_check", system["mcp"]["tools"])
            self.assertEqual(system["mcp"]["endpoint"], "/mcp")

    def test_remote_mcp_endpoint_lists_and_calls_tools(self):
        headers = {"accept": "application/json, text/event-stream", "content-type": "application/json"}
        with TestClient(self.app) as client:
            _, ids = self.snapshots(client)
            init = client.post("/mcp", headers=headers, json={
                "jsonrpc": "2.0", "id": 1, "method": "initialize",
                "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                           "clientInfo": {"name": "test", "version": "1"}}})
            self.assertEqual(init.status_code, 200, init.text)
            listed = client.post("/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
            names = {t["name"] for t in listed.json()["result"]["tools"]}
            self.assertTrue({"assess_staging", "reconcile_delivery", "list_checks", "simulate_check"} <= names)
            called = client.post("/mcp", headers=headers, json={
                "jsonrpc": "2.0", "id": 3, "method": "tools/call",
                "params": {"name": "assess_staging", "arguments": {"project": "two-halls", "snapshot": ids["b_only"]}}})
            data = called.json()["result"]["structuredContent"]
            self.assertEqual(data["proposal"]["promised_halls"], ["B"])

    def test_exports_neutralise_spreadsheet_formulas(self):
        self.assertEqual(spreadsheet_safe("=HYPERLINK(\"x\")"), "'=HYPERLINK(\"x\")")
        self.assertEqual(spreadsheet_safe("@SUM(A1)"), "'@SUM(A1)")
        self.assertEqual(spreadsheet_safe("J17"), "J17")


if __name__ == "__main__":
    unittest.main()

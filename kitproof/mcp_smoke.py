"""External stdio MCP check: launches a separate server process from another directory."""
import asyncio
import json
import sys
import tempfile
from pathlib import Path

from .seed import seed
from .store import Store


async def check(database, seeded, working_directory):
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters
    root = Path(__file__).resolve().parent.parent
    parameters = StdioServerParameters(command=sys.executable,
        args=[str(root / "run_mcp.py"), "--db", str(database)], cwd=working_directory)
    ids = seeded["snapshots"]
    async with Client(parameters, read_timeout_seconds=20) as client:
        listed = await client.list_tools()
        names = {tool.name for tool in listed.tools}
        assert names == {"observe_delivery", "assess_staging", "explain_change", "resolve_source",
                         "reconcile_delivery", "list_checks", "simulate_check"}, names

        async def call(name, **arguments):
            result = await client.call_tool(name, arguments)
            assert not result.is_error, result
            data = result.structured_content
            assert data is not None, result
            return data

        initial = await call("assess_staging", project="two-halls", snapshot=ids["b_only"])
        assert initial["proposal"]["promised_halls"] == ["B"], initial
        assert len([u for u in initial["eligible_units"] if u == "J17"]) == 1
        with Store(database) as store:
            observation = next(o for o in store.load("two-halls", ids["j18"])["observations"] if o["unit_id"] == "J18")
        reading = {k: v for k, v in observation.items()
                   if k not in {"contents_accepted", "acceptance_sources", "item_id"}}
        observed = await call("observe_delivery", project="two-halls", snapshot=ids["b_only"], observation=reading)
        assert observed["snapshot"] == ids["j18"], observed
        replay = await call("observe_delivery", project="two-halls", snapshot=observed["snapshot"], observation=reading)
        assert replay["snapshot"] == observed["snapshot"], replay
        fresh = await call("assess_staging", project="two-halls", snapshot=observed["snapshot"])
        assert fresh["proposal"]["promised_halls"] == ["A"], fresh
        reserved = await call("assess_staging", project="two-halls", snapshot=ids["reserved_b"])
        assert reserved["proposal"]["promised_halls"] == ["B"], reserved
        requested = await call("assess_staging", project="two-halls", snapshot=ids["reserved_b"], requested_packages=["A"])
        assert requested["proposal"]["promised_halls"] == [], requested
        changed = await call("explain_change", project="two-halls", old_snapshot=ids["b_only"], new_snapshot=ids["j18"])
        assert changed["eligibility_gained"] == ["J18"], changed
        for ref in fresh["source_references"]:
            resolved = await call("resolve_source", project="two-halls", reference=ref)
            assert resolved["row"] and resolved["file_hash"], resolved
        missing = await call("resolve_source", project="another-project", reference=fresh["source_references"][0])
        assert missing["error"]["code"] == "missing_source", missing
        unknown = await call("assess_staging", project="two-halls", snapshot="missing")
        assert unknown["error"]["code"] == "missing_snapshot", unknown
        legacy = await call("assess_staging", snapshot={"requirements": {"A": 2, "B": 1}, "priority": ["A", "B"]})
        assert legacy["proposal"]["promised_halls"] == [], legacy
        unreadable = await call("assess_staging", snapshot={"requirements": {"B": 1}, "observations": [
            {"event_id": "covered", "station": "R2", "image_hash": "replay", "time": 1,
             "unit_id": None, "evidence_quality": "unreadable", "source": "replay:covered"}]})
        assert unreadable["next_useful_check"]["station"] == "R2", unreadable
        tied = await call("assess_staging", snapshot={"requirements": {"A": 1, "B": 1}, "observations": [
            {"event_id": "tie", "station": "R1", "image_hash": "replay", "time": 1,
             "unit_id": "J17", "contents_accepted": True, "source": "replay:tie"}]})
        assert tied["tied_plans"] == [["A"], ["B"]] and tied["human_review_required"], tied
        return {"transport": "stdio, separate process, different working directory", "sdk": "mcp==2.3.0",
                "evidence_mode": seeded["evidence_mode"], "checks": "B -> A -> reserved B; replay; sources; errors; legacy JSON", "result": "passed"}


def main():
    with tempfile.TemporaryDirectory(prefix="kitproof-mcp-") as temp:
        database = Path(temp) / "project.sqlite3"
        result = asyncio.run(check(database, seed(database), temp))
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

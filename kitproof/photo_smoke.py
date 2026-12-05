"""Real OCR -> saved image evidence -> external stdio MCP, using synthetic cards.

This is a transport and development check, not a real-camera or blind result.
"""
import argparse
import asyncio
import base64
import hashlib
import json
from pathlib import Path
import sys
import tempfile

from .photos import PhotoFlow, tesseract_command
from .seed import seed
from .store import Store


async def check(database, working_directory):
    from mcp import Client
    from mcp.client.stdio import StdioServerParameters
    root = Path(__file__).resolve().parent.parent
    seeded = seed(database)
    project, ids = seeded["project"], seeded["snapshots"]
    captures = {}
    with Store(database) as store:
        flow = PhotoFlow(store)
        for name, tick in (("j17-g1", 1), ("j17-r1", 2), ("j18-r2", 4),
                           ("unreadable-r2", 3), ("unknown-j42-r2", 5)):
            captures[name] = flow.capture(project, ids["b_only"],
                (root / "fixtures/photos" / f"{name}.png").read_bytes(), tick=tick,
                input_kind="synthetic_test_image")
    assert captures["j18-r2"]["reading"]["unit_id"] == "J18", captures["j18-r2"]["classification"]
    assert captures["unreadable-r2"]["reading"]["unit_id"] is None
    parameters = StdioServerParameters(command=sys.executable,
        args=[str(root / "run_mcp.py"), "--db", str(database)], cwd=working_directory)
    async with Client(parameters, read_timeout_seconds=20) as client:
        async def call(name, **kwargs):
            result = await client.call_tool(name, dict(project=project, **kwargs))
            assert not result.is_error and result.structured_content, result
            data = result.structured_content
            assert "error" not in data, data
            return data

        async def observe(snapshot, name):
            result = await call("observe_delivery", snapshot=snapshot, observation=captures[name]["reading"])
            return result["snapshot"], await call("assess_staging", snapshot=result["snapshot"])

        initial = await call("assess_staging", snapshot=ids["photo_start"])
        assert initial["proposal"]["promised_halls"] == []
        duplicate, seen = await observe(ids["photo_start"], "j17-g1")
        assert seen["proposal"]["promised_halls"] == ["B"]
        duplicate, seen = await observe(duplicate, "j17-r1")
        duplicate, seen = await observe(duplicate, "j17-g1")
        assert seen["eligible_units"].count("J17") == 1
        assert seen["proposal"]["promised_halls"] == ["B"]
        assert next(f for f in seen["findings"] if f["unit_id"] == "J17")["location"] == "R1"
        unresolved, unreadable = await observe(duplicate, "unreadable-r2")
        assert unreadable["proposal"]["promised_halls"] == ["B"]
        assert any(r["station"] == "R2" and r["reason"] == "unreadable" for r in unreadable["review_requests"])
        changed, after = await observe(unresolved, "j18-r2")
        assert after["proposal"]["promised_halls"] == ["A"]
        repeated, replay = await observe(changed, "j18-r2")
        assert repeated == changed
        _, reserved = await observe(ids["reserved_b"], "j18-r2")
        assert reserved["proposal"]["promised_halls"] == ["B"]
        _, unknown = await observe(ids["b_only"], "unknown-j42-r2")
        assert "J42" not in unknown["eligible_units"]
        assert unknown["proposal"]["promised_halls"] == ["B"]
        diff = await call("explain_change", old_snapshot=ids["b_only"], new_snapshot=changed)
        assert diff["before_proposal"] == ["B"] and diff["after_proposal"] == ["A"]
        source = await call("resolve_source", reference=captures["j18-r2"]["reading"]["source"])
        crop = await call("resolve_source", reference=source["asset_ref"])
        photo = await call("resolve_source", reference=source["provenance"]["photo_ref"])
        for asset in (crop, photo):
            content = base64.b64decode(asset["content_base64"])
            assert hashlib.sha256(content).hexdigest() == asset["file_hash"]
        return {"result": "passed", "input_kind": "synthetic_test_images_not_camera_photos",
                "transport": "external stdio MCP, separate working directory",
                "ocr": captures["j18-r2"]["provenance"]["ocr"], "ocr_threshold": 85,
                "checks": ["duplicate J17 counts once", "stale gate image cannot move J17 back",
                           "unreadable label stays unresolved", "J18 changes B to A", "replay is idempotent",
                           "B reservation survives", "unknown label cannot invent accepted stock",
                           "old snapshot and source crops remain accessible"],
                "ocr_ms": {n: c["ocr_elapsed_ms"] for n, c in captures.items()}, "api_cost_usd": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if not tesseract_command():
        parser.error("Install Tesseract 5 or set TESSERACT_CMD before running this check")
    with tempfile.TemporaryDirectory(prefix="kitproof-photo-smoke-") as folder:
        result = asyncio.run(check(Path(folder) / "project.sqlite3", folder))
    text = json.dumps(result, indent=2)
    print(text)
    if args.out:
        Path(args.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()

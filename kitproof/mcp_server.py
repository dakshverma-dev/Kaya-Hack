"""MCP 2.3 adapter. Keep stdout exclusively for the stdio protocol."""
import argparse
import os
from typing import Any, Optional, Union

from . import tools
from .store import Store


def build_server(database=None):
    try:
        from mcp.server import MCPServer
    except ImportError as exc:
        raise RuntimeError("Install requirements.txt to run MCP; the JSON CLI needs no packages") from exc
    database = database or os.environ.get("KITPROOF_DB", ".kitproof/kitproof.sqlite3")
    server = MCPServer("kitproof", version=tools.SCHEMA_VERSION, log_level="WARNING",
                       instructions="Advisory staging only. Open evidence sources. Never infer stock from a slip.")

    def stored(action):
        try:
            with Store(database) as store:
                return action(store)
        except (ValueError, OSError) as exc:
            return {"schema_version": tools.SCHEMA_VERSION,
                    "confidence": {"score": 0, "scale": "0-100", "kind": "unresolved_error", "calibrated_probability": False},
                    "error": {"code": getattr(exc, "code", "invalid_input"), "message": str(exc)},
                    "review_requests": [{"check": "Correct or provide the referenced project record"}]}

    @server.tool(structured_output=True)
    def observe_delivery(snapshot: Union[str, dict], project: Optional[str] = None,
                         observation: Optional[dict] = None) -> dict[str, Any]:
        """Resolve a JSON replay, or append a sourced reading to a project snapshot.

        Stored observations require an archived source from the local upload/import adapter.
        Acceptance is derived from the tally. No OCR or reservation write happens here.
        """
        if isinstance(snapshot, dict):
            return tools.observe_delivery(snapshot)
        return stored(lambda store: store.observe(project, snapshot, observation))

    @server.tool(structured_output=True)
    def assess_staging(snapshot: Union[str, dict], project: Optional[str] = None,
                       requested_packages: Optional[list[str]] = None) -> dict[str, Any]:
        """Assess a project snapshot ID (or a JSON replay). Tied plans require human choice."""
        if isinstance(snapshot, dict):
            if requested_packages is not None:
                raise ValueError("Package filtering uses the stored-project interface")
            return tools.assess_staging(snapshot)
        return stored(lambda store: store.assess(project, snapshot, requested_packages))

    @server.tool(structured_output=True)
    def explain_change(old_snapshot: Union[str, dict], new_snapshot: Union[str, dict],
                       project: Optional[str] = None) -> dict[str, Any]:
        """Explain changed evidence, policy and proposals between two immutable snapshots."""
        if isinstance(old_snapshot, dict) and isinstance(new_snapshot, dict):
            return tools.explain_change(old_snapshot, new_snapshot)
        if not isinstance(old_snapshot, str) or not isinstance(new_snapshot, str):
            raise ValueError("Use two snapshot IDs or two JSON snapshots")
        return stored(lambda store: store.compare(project, old_snapshot, new_snapshot))

    @server.tool(structured_output=True)
    def reconcile_delivery(project: str, snapshot: str) -> dict[str, Any]:
        """Follow every unit from delivery note to accepted tally, sighting, verification and pick list."""
        return stored(lambda store: store.reconcile(project, snapshot))

    @server.tool(structured_output=True)
    def list_checks(project: str, snapshot: str) -> dict[str, Any]:
        """All pending storekeeper checks, most useful first, with whether each could change the plan."""
        return stored(lambda store: store.checks(project, snapshot))

    @server.tool(structured_output=True)
    def simulate_check(project: str, snapshot: str, unit_id: str) -> dict[str, Any]:
        """Hypothetical plan if one named unit's pending check passed. Nothing is saved."""
        return stored(lambda store: store.simulate(project, snapshot, unit_id))

    @server.tool(structured_output=True)
    def resolve_source(project: str, reference: str) -> dict[str, Any]:
        """Open a cited CSV row or archived crop. Missing sources return a structured error."""
        return stored(lambda store: store.resolve(project, reference))

    return server


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=os.environ.get("KITPROOF_DB", ".kitproof/kitproof.sqlite3"))
    args = parser.parse_args()
    build_server(args.db).run(transport="stdio")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

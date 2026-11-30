"""MCP binding for the KitProof tools.

This is a *thin* adapter: all decision logic lives in `kitproof/tools.py` and is
fully tested there and runnable via that module's CLI. This file only exposes the
same three functions over the Model Context Protocol so an external MCP client
(the stand-in "Amber" client in the demo) can call them.

STATUS: UNVERIFIED against a running SDK. The `mcp` package is not installed in
the current environment, so the exact registration API below has not been executed.
Install `mcp==2.3.0` (server class `MCPServer`, per the team build note) and run
`python -m kitproof.mcp_server` to verify, then record the result in progress.md.
Treat the CLI in kitproof/tools.py as the proven path until then.
"""

from __future__ import annotations

from . import tools


def build_server():
    """Construct and return the MCP server with the three KitProof tools registered.

    Kept in one place so the registration surface is easy to adjust once the exact
    mcp==2.3.0 API is confirmed against the installed package.
    """
    try:
        from mcp.server import MCPServer  # type: ignore
    except Exception as exc:  # pragma: no cover - depends on an optional package
        raise RuntimeError(
            "The 'mcp' package is not available. Install mcp==2.3.0 to run the MCP "
            "server, or use the zero-dependency CLI: python -m kitproof.tools <tool> <input.json>"
        ) from exc

    server = MCPServer("kitproof")

    @server.tool()
    def observe_delivery(snapshot: dict) -> dict:
        """Resolve object-photo sightings into per-unit findings and requested checks."""
        return tools.observe_delivery(snapshot)

    @server.tool()
    def assess_staging(snapshot: dict) -> dict:
        """Decide which halls can be promised a complete kit, with evidence and the next check."""
        return tools.assess_staging(snapshot)

    @server.tool()
    def explain_change(old_snapshot: dict, new_snapshot: dict) -> dict:
        """Explain how the staging proposal changed between two snapshots, and why."""
        return tools.explain_change(old_snapshot, new_snapshot)

    return server


def main() -> int:  # pragma: no cover - requires the mcp package + a transport
    server = build_server()
    server.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

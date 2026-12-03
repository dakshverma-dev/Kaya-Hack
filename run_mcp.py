"""Absolute-path entry point for MCP hosts, independent of their working directory."""
from kitproof.mcp_server import main

if __name__ == "__main__":
    raise SystemExit(main())

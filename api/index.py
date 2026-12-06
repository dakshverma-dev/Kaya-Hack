"""Vercel ASGI entrypoint. All mutable files belong under the runtime's /tmp."""
import os
from pathlib import Path

from kitproof.web import build_app

root = Path(os.environ.get("KITPROOF_RUNTIME_DIR", "/tmp/kitproof"))
root.mkdir(parents=True, exist_ok=True)
app = build_app(root / "template.sqlite3", public=True, workspaces=root / "workspaces")

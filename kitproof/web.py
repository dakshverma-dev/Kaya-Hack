"""Paired local phone upload, evidence board and printable staging sheet.

Run: python -m kitproof.web --demo
All decisions use Store, the same service called by the MCP tools.
"""
import argparse
import asyncio
import contextlib
import statistics
import base64
import binascii
import hmac
import io
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import socket
import sqlite3
import tempfile
import threading
import time
import zipfile
from collections import deque
from urllib.parse import urlsplit

from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse, Response
from starlette.routing import Route

from . import assistant
from .accounts import SESSION_TTL, AccountError, Accounts, secret_from_env, storage_from_env
from .photos import MAX_BYTES, PhotoFlow, reader_available
from .import_csv import COLUMNS
from .seed import seed
from .store import ProjectError, Store

STATIC = Path(__file__).with_name("web_assets")
MAX_REQUEST = 17 * 1024 * 1024
FONTS = {p.name for p in (STATIC / "fonts").glob("*.woff2")}
PAGE_IMAGES = (  # photographs and screens on the landing page
    "hero-yard.webp",
    "shot-proof.webp",
    "carton-j17.webp",
    "carton-j18.webp",
    "carton-covered.webp",
    "closing-dawn.webp",
    "tall-j18.webp",
    "tall-rack.webp",
    "wide-gate.webp",
    "wide-rack.webp",
    "wide-j18.webp",
    "wide-covered.webp",
    "step-start.webp",
    "step-reading.webp",
    "step-plan.webp",
)
LANDING = {"/welcome", "/welcome.css", "/welcome.js", "/icon.svg", *("/" + image for image in PAGE_IMAGES)}
WORKSPACE = re.compile(r"g-[A-Za-z0-9_-]{22,64}\Z")  # guest workspaces; accounts use u-
MUTATING = {"/api/capture", "/api/demo-reading", "/api/observe", "/api/replay", "/api/import", "/api/reset",
            "/api/event", "/api/checks/update", "/api/settings", "/api/field-test/start", "/api/field-trial"}
FIELD_TEST = Path(__file__).resolve().parent.parent / "fixtures" / "field_test"
REAL_PHOTO_RESULTS = Path(__file__).resolve().parent / "real_photo_results.json"
DEV_MANIFEST = Path(__file__).resolve().parent.parent / "data" / "dev" / "manifest.json"
# Recorded single-prompt model baseline (docs/DEVELOPMENT_RESULTS.md, prompts-and-docs branch,
# 6 Dec 2026, product commit 2f55bd7). Kept as recorded; it is not re-run on the server.
RECORDED_MODEL_BASELINE = {
    "system": "gemma3:4b single prompt (recorded)", "recorded": True, "scenes": 24,
    "exact": {"num": 2, "den": 24}, "false_ready": {"num": 8, "den": 23},
    "decisive_coverage": {"num": 2, "den": 17}, "sent_to_review": {"num": 0, "den": 7},
    "next_check_ok": {"num": 0, "den": 6}, "unsupported_units": 18, "invalid_promised_halls": 28,
    "system_failures": 0, "latency_ms": {"cold_mean": 10150.752, "warm_mean": 10790.981},
    "cost_per_run_usd": 0.0}
MAX_WORKSPACE_BYTES = 60 * 1024 * 1024
AI_PER_MINUTE = 12
# Public demo limits: each visitor gets a private copy of the sample, OCR runs
# at most two at a time, and one workspace may read at most 20 photos a minute.
OCR_SLOTS = threading.BoundedSemaphore(2)
OCR_PER_MINUTE = 20
WORKSPACE_TTL = 24 * 3600
MAX_WORKSPACES = 400


def local_addresses():
    try:
        return sorted({ip for ip in socket.gethostbyname_ex(socket.gethostname())[2]
                       if not ip.startswith("127.")})
    except OSError:
        return []


def build_app(database=".kitproof/kitproof.sqlite3", *, token=None, demo=False, hosts=None,
              public=False, workspaces=None, account_store=None, secret=None):
    """Build the web app.

    Local mode (default) requires the printed pairing link. Public mode is for a
    hosted demonstration: every browser gets its own private copy of the sample
    project, so one visitor's readings never change another visitor's plan.
    """
    token = token or secrets.token_urlsafe(24)
    template = Path(database)
    demo_data = seed(template) if (demo or public) else None
    with Store(template) as store:
        PhotoFlow(store)
        store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
    workspace_root = Path(workspaces or template.parent / "workspaces")
    if public:
        workspace_root.mkdir(parents=True, exist_ok=True)
    workspace_lock = threading.Lock()
    ocr_history = {}
    ai_history = {}
    auth_history = {}
    ai_cache = {}
    remote_versions = {}
    metrics = {"decision_ms": deque(maxlen=300), "ocr_ms": deque(maxlen=300), "model_ms": deque(maxlen=300)}
    evaluation_cache = {}
    accounts = None
    if public:
        data_root = template.parent / "account-data"
        accounts = Accounts(account_store or storage_from_env(data_root), secret or secret_from_env(data_root))

    def workspace_path(workspace):
        return workspace_root / f"{workspace}.sqlite3"

    def prune_workspaces():
        now = time.time()
        files = sorted(workspace_root.glob("*.sqlite3"), key=lambda p: p.stat().st_mtime)
        for index, path in enumerate(files):
            if now - path.stat().st_mtime > WORKSPACE_TTL or len(files) - index > MAX_WORKSPACES:
                for suffix in ("", "-wal", "-shm"):
                    Path(str(path) + suffix).unlink(missing_ok=True)

    def open_workspace(workspace, *, reset=False):
        path = workspace_path(workspace)
        with workspace_lock:
            if reset or not path.exists():
                prune_workspaces()
                for suffix in ("-wal", "-shm"):
                    Path(str(path) + suffix).unlink(missing_ok=True)
                partial = path.with_suffix(".tmp")
                shutil.copyfile(template, partial)
                os.replace(partial, path)
            else:
                os.utime(path)
        return path

    def remote_key(workspace):
        return f"workspaces/{workspace}.sqlite3"

    def open_account_workspace(workspace, *, check_remote=False):
        """Local copy of an account's workspace, refreshed from durable storage when it changed."""
        path = workspace_path(workspace)
        with workspace_lock:
            remote = accounts.storage.version(remote_key(workspace)) if (check_remote or not path.exists()) else None
            if remote and remote != remote_versions.get(workspace):
                found = accounts.storage.load(remote_key(workspace))
                if found:
                    for suffix in ("-wal", "-shm"):
                        Path(str(path) + suffix).unlink(missing_ok=True)
                    partial = path.with_suffix(".tmp")
                    partial.write_bytes(found[0])
                    os.replace(partial, path)
                    remote_versions[workspace] = found[1]
            if not path.exists():
                partial = path.with_suffix(".tmp")
                shutil.copyfile(template, partial)
                os.replace(partial, path)
            os.utime(path)
        return path

    def save_account_workspace(workspace, source=None):
        path = Path(source) if source else workspace_path(workspace)
        with workspace_lock:
            connection = sqlite3.connect(path)
            try:
                connection.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            finally:
                connection.close()
            data = path.read_bytes()
            remote_versions[workspace] = accounts.storage.save(remote_key(workspace), data)
            if source:
                target = workspace_path(workspace)
                partial = target.with_suffix(".tmp")
                partial.write_bytes(data)
                os.replace(partial, target)

    def allowed(history, key, limit, window=60):
        now = time.monotonic()
        recent = history.setdefault(key, deque())
        while recent and now - recent[0] > window:
            recent.popleft()
        if len(recent) >= limit:
            return False
        recent.append(now)
        return True

    def client_ip(request):
        forwarded = request.headers.get("x-forwarded-for", "")
        return forwarded.split(",")[0].strip() or (request.client.host if request.client else "unknown")

    def session_cookie(response, request, value):
        secure = request.headers.get("x-forwarded-proto", request.url.scheme) == "https"
        if value:
            response.set_cookie("kitproof_session", value, httponly=True, samesite="lax", secure=secure,
                                max_age=SESSION_TTL)
        else:
            response.delete_cookie("kitproof_session", httponly=True, samesite="lax", secure=secure)
        return response

    def database_for(request):
        return request.state.database if public else template

    def ocr_allowed(key):
        now = time.monotonic()
        recent = ocr_history.setdefault(key, deque())
        while recent and now - recent[0] > 60:
            recent.popleft()
        if len(recent) >= OCR_PER_MINUTE:
            return False
        recent.append(now)
        return True

    async def body(request):
        chunks, size = [], 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_REQUEST:
                raise ProjectError("too_large", "Choose an image under 12 MB")
            chunks.append(chunk)
        try:
            data = json.loads(b"".join(chunks))
        except (ValueError, UnicodeError) as exc:
            raise ProjectError("invalid_json", "The request must contain valid JSON") from exc
        if not isinstance(data, dict):
            raise ProjectError("invalid_json", "The request must be a JSON object")
        return data

    def required(data, key):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip() or len(value) > 500:
            raise ProjectError("invalid_input", f"Provide a valid {key}")
        return value

    def query_flag(request, name):
        return request.query_params.get(name) in {"1", "true", "yes"}

    def state(query, database):
        with Store(database) as store:
            projects = [r[0] for r in store.db.execute("SELECT DISTINCT project FROM snapshots ORDER BY project")]
            project = query.get("project") or ("two-halls" if "two-halls" in projects else next(iter(projects), ""))
            rows = store.db.execute("SELECT snapshot_id FROM snapshots WHERE project=? ORDER BY rowid DESC LIMIT 100",
                                    (project,)).fetchall()
            snapshots = [r[0] for r in rows]
            selected = query.get("snapshot") or (demo_data["snapshots"]["b_only"]
                        if demo_data and project == demo_data["project"] else next(iter(snapshots), None))
            started = time.perf_counter()
            assessment = store.assess(project, selected) if selected else None
            if assessment:
                metrics["decision_ms"].append((time.perf_counter() - started) * 1000)
            captures = PhotoFlow(store).list(project)
            payload = store.load(project, selected) if selected else {}
            labels = {v: k for k, v in demo_data["snapshots"].items()} if demo_data and project == demo_data["project"] else {}
            photo_refs = {c["reading"]["source"] for c in captures if c["reading"]}
            if assessment:
                count = len(photo_refs & set(assessment["source_references"]))
                assessment["photo_evidence_count"] = count
                assessment["evidence_label"] = (f"{count} uploaded crop(s) + project records" if count
                    else "Synthetic recorded replay · no photos" if project == "two-halls" and demo_data
                    else "Imported records · check source provenance")
            source_labels = {}
            file_labels = {"bom.csv": "Material list", "tally.csv": "Accepted tally", "slip.csv": "Delivery note",
                           "schedule.csv": "Shift priority", "reservations.csv": "Reservation", "events.csv": "Stock event"}
            for ref in assessment.get("source_references", []) if assessment else []:
                row = store.db.execute("SELECT metadata FROM sources WHERE project=? AND ref=?", (project, ref)).fetchone()
                if row:
                    source = json.loads(row[0])
                    source_labels[ref] = file_labels.get(source.get("file"),
                        "Photo reading" if source.get("kind") == "observation" else
                        "Sighting · " + source.get("row", {}).get("station", "record") if source.get("file") == "observations.csv" else "Project record")
            return {"projects": projects, "project": project, "snapshot": selected,
                    "snapshots": [{"id": s, "label": labels.get(s, "Saved observation")} for s in snapshots],
                    "assessment": assessment, "captures": captures,
                    "records": {key: payload.get(key, []) for key in
                                ("requirements", "priority", "priority_groups", "reservations", "tally", "slip", "observations", "events", "record_sources")},
                    "source_labels": source_labels,
                    "ocr_available": reader_available(), "demo": bool(demo_data and project == "two-halls")}

    async def api(request):
        database = database_for(request)
        try:
            path = request.url.path
            if path == "/api/state":
                result = await asyncio.to_thread(state, request.query_params, database)
                result["public_demo"] = public
                account = getattr(request.state, "account", None) if public else None
                result["account"] = Accounts.public(account[1]) if account else None
                result["ai"] = assistant.status()
                result["storage"] = accounts.storage.kind if accounts else "local"
                return JSONResponse(result)
            if path in {"/api/reconcile", "/api/checks", "/api/simulate-priority"}:
                query = request.query_params
                project, snapshot = required(query, "project"), required(query, "snapshot")

                def read():
                    with Store(database) as store:
                        if path == "/api/reconcile":
                            return store.reconcile(project, snapshot)
                        if path == "/api/checks":
                            return store.checks(project, snapshot)
                        order = [h.strip() for h in required(query, "order").split(",") if h.strip()]
                        return store.simulate_order(project, snapshot, order)
                return JSONResponse(await asyncio.to_thread(read))
            if path == "/api/settings" and request.method == "GET":
                query = request.query_params
                project = required(query, "project")

                def read_settings():
                    with Store(database) as store:
                        saved = store.settings(project)
                        snapshot = query.get("snapshot")
                        context = store.label_context(project, snapshot) if snapshot else {"known_units": [], "known_stations": []}
                        text = query.get("test")
                        verdict = None
                        if text:
                            from .photos import classify
                            words = [{"text": t, "score": 99, "box": [0, 0, 0, 0]} for t in text.split()[:6]]
                            verdict = classify(words, None, known_units=context["known_units"],
                                               known_stations=context["known_stations"],
                                               unit_masks=saved["unit_masks"] or None,
                                               station_masks=saved["station_masks"] or None)
                        return dict(saved, known_units=len(context["known_units"]),
                                    known_stations=len(context["known_stations"]),
                                    examples=context["known_units"][:6], test=verdict,
                                    defaults={"unit_masks": "J##+", "station_masks": "G#+, R#+"})
                return JSONResponse(await asyncio.to_thread(read_settings))
            if path == "/api/field-kit/qr":
                text = request.query_params.get("text", "")
                if not re.fullmatch(r"[A-Z0-9][A-Z0-9-]{0,19}", text):
                    raise ProjectError("invalid_input", "QR text must be a label such as KP-0101")

                def qr():
                    import cv2
                    import numpy
                    code = cv2.QRCodeEncoder.create().encode(text)
                    big = cv2.resize(code, (code.shape[1] * 10, code.shape[0] * 10), interpolation=cv2.INTER_NEAREST)
                    ok, png = cv2.imencode(".png", numpy.pad(big, 40, constant_values=255))
                    return png.tobytes()
                try:
                    image = await asyncio.to_thread(qr)
                except ImportError as exc:
                    raise ProjectError("missing_qr", "QR codes need OpenCV on the server") from exc
                return Response(image, media_type="image/png", headers={"Cache-Control": "public, max-age=86400"})
            if path in {"/api/field-trials", "/api/field-trials.csv"}:
                project = required(request.query_params, "project")

                def read_trials():
                    with Store(database) as store:
                        return store.trials(project)
                report = await asyncio.to_thread(read_trials)
                if path.endswith(".csv"):
                    import csv as _csv
                    from .store import spreadsheet_safe
                    out = io.StringIO()
                    writer = _csv.writer(out)
                    writer.writerow(["capture_id", "truth_unit", "truth_rack", "read_unit", "read_rack", "outcome",
                                     "quality", "light", "distance", "angle", "label", "code_read", "ocr_ms", "device",
                                     "recorded_at"])
                    for t in report["trials"]:
                        c = t["conditions"]
                        writer.writerow([spreadsheet_safe(v) for v in (
                            t["capture_id"], t["truth_unit"], t["truth_rack"], t["read_unit"], t["read_rack"],
                            t["outcome"], t["quality"], c.get("light"), c.get("distance"), c.get("angle"),
                            c.get("label"), t["code_read"], t["ocr_ms"], t["device"], t["recorded_at"])])
                    return Response(out.getvalue(), media_type="text/csv", headers={
                        "Content-Disposition": f'attachment; filename="kitproof-field-trials-{re.sub(r"[^A-Za-z0-9_-]+", "-", project)[:40]}.csv"'})
                return JSONResponse(report)
            if path == "/api/real-photos":
                if not REAL_PHOTO_RESULTS.exists():
                    raise ProjectError("missing_results", "The real-photo benchmark has not been run")
                return JSONResponse(json.loads(REAL_PHOTO_RESULTS.read_text(encoding="utf-8")))
            if path == "/api/evaluation":
                if "report" not in evaluation_cache or query_flag(request, "refresh"):
                    from .evaluate import evaluate
                    report = await asyncio.to_thread(evaluate, DEV_MANIFEST, ("kitproof", "slip_count"))
                    for system in report["systems"]:
                        system.pop("run_metadata", None)
                    report["manifest"] = "data/dev/manifest.json"
                    if report.get("commit", "unknown").startswith("unknown"):
                        report["commit"] = (os.environ.get("VERCEL_GIT_COMMIT_SHA") or "deployed build")[:12]
                    manifest = json.loads(DEV_MANIFEST.read_text(encoding="utf-8"))
                    report["descriptions"] = {s["id"]: s.get("description", "") for s in manifest["scenes"]}
                    report["recorded_baselines"] = [RECORDED_MODEL_BASELINE]
                    report["caveat"] = ("Team-authored typed development scenes, not blind, photo or field accuracy. "
                                        "KitProof and the slip-count baseline are re-run live on this server; "
                                        "the model baseline is the recorded 6 Dec 2026 run.")
                    evaluation_cache["report"] = report
                return JSONResponse(evaluation_cache["report"])
            if path == "/api/system":
                def summary(values):
                    values = list(values)
                    if not values:
                        return None
                    ordered = sorted(values)
                    return {"samples": len(values), "mean": round(statistics.fmean(values), 2),
                            "p95": round(ordered[min(len(ordered) - 1, int(0.95 * len(ordered)))], 2)}
                from .photos import tesseract_command, library_reader
                engine = "unavailable"
                command = tesseract_command()
                if command:
                    try:
                        import subprocess
                        engine = subprocess.run([command, "--version"], capture_output=True, text=True,
                                                timeout=5).stdout.splitlines()[0]
                    except Exception:
                        engine = "tesseract (version unknown)"
                elif library_reader():
                    engine = library_reader().tesseract_version().splitlines()[0] + " (in-process)"
                from . import tools as _tools
                return JSONResponse({
                    "decision_engine": {"name": "KitProof eligibility + exact pruned allocation",
                                        "schema": _tools.SCHEMA_VERSION, "latency_ms": summary(metrics["decision_ms"]),
                                        "cost_usd": 0},
                    "label_reader": {"name": engine, "settings": "English, page segmentation 11, word score >= 85",
                                     "latency_ms": summary(metrics["ocr_ms"]), "cost_usd": 0,
                                     "runs": "On this server; images are not sent anywhere"},
                    "models": dict(assistant.status(), latency_ms=summary(metrics["model_ms"]),
                                   cost="Billed by the Hugging Face provider per token; no KitProof markup",
                                   role="Advisory explanations and cross-checks only"),
                    "mcp": {"endpoint": "/mcp", "transport": "Streamable HTTP (stateless, JSON)",
                            "tools": ["assess_staging", "observe_delivery", "explain_change", "reconcile_delivery",
                                      "list_checks", "simulate_check", "resolve_source"],
                            "project": demo_data["project"] if demo_data else None,
                            "snapshots": demo_data["snapshots"] if demo_data else {}},
                    "storage": accounts.storage.kind if accounts else "local",
                    "measured_on": "this server instance since it started"})
            if path == "/api/auth/me":
                account = getattr(request.state, "account", None) if public else None
                return JSONResponse({"account": Accounts.public(account[1]) if account else None,
                                     "ai": assistant.status(), "public": public})
            if path == "/api/timeline":
                project = required(request.query_params, "project")

                def timeline():
                    with Store(database) as store:
                        return store.timeline(project)
                return JSONResponse(await asyncio.to_thread(timeline))
            if path == "/api/simulate":
                query = request.query_params
                project, snapshot, unit = required(query, "project"), required(query, "snapshot"), required(query, "unit")

                def simulate():
                    with Store(database) as store:
                        return store.simulate(project, snapshot, unit)
                return JSONResponse(await asyncio.to_thread(simulate))
            if path == "/api/audit-pack":
                query = request.query_params
                project, snapshot = required(query, "project"), required(query, "snapshot")

                def pack():
                    with Store(database) as store:
                        return store.audit_pack(project, snapshot)
                content = await asyncio.to_thread(pack)
                name = re.sub(r"[^A-Za-z0-9_-]+", "-", project)[:40] or "project"
                return Response(content, media_type="application/zip", headers={
                    "Content-Disposition": f'attachment; filename="kitproof-audit-{name}-{snapshot[5:17]}.zip"'})
            if path == "/api/sample-photo":
                name = request.query_params.get("name")
                if name in {"scene-j17-g1", "scene-j17-r1", "scene-j18-r2", "scene-unreadable-r2"}:
                    return Response((STATIC.parent.parent / "fixtures" / "photos" / "generated" / (name[6:] + ".jpg")).read_bytes(), media_type="image/jpeg")
                if name not in {"j17-g1", "j17-r1", "j18-r2", "unreadable-r2"}:
                    raise ProjectError("missing_sample", "Choose one of the supplied sample images")
                return Response((STATIC.parent.parent / "fixtures" / "photos" / (name + ".png")).read_bytes(), media_type="image/png")
            if path == "/api/records-template":
                output = io.BytesIO()
                with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
                    for name, columns in COLUMNS.items():
                        archive.writestr(name + ".csv", ",".join(sorted(columns)) + "\n")
                    archive.writestr("READ-ME.txt", "Fill the CSV files with your project records. Keep all seven files, including headers for empty tables. BOM quantities are indivisible kit units. Each physical unit has its own ID. A delivery slip is only a claim; accepted tally contents and a readable current sighting are also required. Do not include people or confidential information.\n")
                return Response(output.getvalue(), media_type="application/zip",
                                headers={"Content-Disposition": 'attachment; filename="kitproof-record-templates.zip"'})
            if path in {"/api/source", "/api/asset", "/api/change"}:
                query = request.query_params
                project = required(query, "project")

                def resolve():
                    with Store(database) as store:
                        if path == "/api/change":
                            return store.compare(project, required(query, "old"), required(query, "new"))
                        return store.resolve(project, required(query, "ref"))

                result = await asyncio.to_thread(resolve)
                if path == "/api/asset":
                    if result["kind"] != "asset":
                        raise ProjectError("invalid_asset", "This source is a record, not an image")
                    content = base64.b64decode(result["content_base64"])
                    mime = ("image/png" if content.startswith(b"\x89PNG\r\n") else
                            "image/jpeg" if content.startswith(b"\xff\xd8") else
                            "image/webp" if content.startswith(b"RIFF") and content[8:12] == b"WEBP" else None)
                    if not mime:
                        raise ProjectError("invalid_asset", "This source is not a supported image")
                    return Response(content, media_type=mime)
                result.pop("content_base64", None)
                return JSONResponse(result)
            data = await body(request)
            if path.startswith("/api/auth/"):
                if not public:
                    raise ProjectError("not_public", "Accounts are only used by the hosted app")
                return await auth(request, path, data)
            if path.startswith("/api/ai/"):
                return await ai(request, path, data, database)
            if path == "/api/reset":
                if not public:
                    raise ProjectError("not_public", "Reset is only available in the hosted demonstration")
                await asyncio.to_thread(open_workspace, request.state.workspace, reset=True)
                return JSONResponse({"status": "reset"})
            if path == "/api/field-test/start":
                def start():
                    with Store(database) as store:
                        existing = {r[0] for r in store.db.execute("SELECT DISTINCT project FROM snapshots")}
                        if "field-test" in existing:
                            row = store.db.execute("SELECT snapshot_id FROM snapshots WHERE project='field-test' "
                                                   "ORDER BY rowid DESC LIMIT 1").fetchone()
                            return {"project": "field-test", "snapshot": row[0], "existing": True}
                        snapshot = store.import_csv("field-test", FIELD_TEST)
                        store.save_settings("field-test", "KP-####", "R#+")
                        return {"project": "field-test", "snapshot": snapshot, "existing": False}
                return JSONResponse(await asyncio.to_thread(start))
            if path == "/api/field-trial":
                project = required(data, "project")

                def trial():
                    with Store(database) as store:
                        return store.record_trial(project, required(data, "capture_id"), data.get("truth_unit"),
                                                  data.get("truth_rack"), data.get("conditions"), data.get("device", ""))
                return JSONResponse(await asyncio.to_thread(trial))
            if path == "/api/settings":
                project = required(data, "project")

                def save():
                    with Store(database) as store:
                        return store.save_settings(project, data.get("unit_masks", ""), data.get("station_masks", ""))
                return JSONResponse(await asyncio.to_thread(save))
            if path == "/api/checks/update":
                project = required(data, "project")

                def update():
                    with Store(database) as store:
                        return store.update_check(project, required(data, "key"), data.get("status"),
                                                  data.get("assignee", ""), data.get("note", ""))
                return JSONResponse(await asyncio.to_thread(update))
            if path == "/api/event":
                project, snapshot = required(data, "project"), required(data, "snapshot")

                def record():
                    with Store(database) as store:
                        return store.record_event(project, snapshot, data.get("type"), data.get("unit_id"),
                                                  data.get("hall"), data.get("note", ""))
                return JSONResponse(await asyncio.to_thread(record))
            if path == "/api/import":
                project = required(data, "project")
                files = data.get("files")
                allowed = {name + ".csv" for name in COLUMNS}
                if not isinstance(files, dict) or set(files) != allowed:
                    raise ProjectError("invalid_records", "Choose all seven CSV files from the template")
                if any(not isinstance(text, str) or len(text.encode("utf-8")) > 1024 * 1024 for text in files.values()):
                    raise ProjectError("too_large", "Each CSV file must be text under 1 MB")
                if demo_data and project == demo_data["project"]:
                    raise ProjectError("sample_project", "Use a different project name so the sample stays available")
                if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 ._-]{0,63}", project):
                    raise ProjectError("invalid_project", "Use up to 64 letters, digits, spaces, dots, dashes or underscores")

                def import_records():
                    with tempfile.TemporaryDirectory(prefix="kitproof-import-") as folder:
                        for name, text in files.items():
                            (Path(folder) / name).write_text(text, encoding="utf-8", newline="")
                        with Store(database) as store:
                            return {"project": project, "snapshot": store.import_csv(project, folder)}
                return JSONResponse(await asyncio.to_thread(import_records))
            project, snapshot = required(data, "project"), required(data, "snapshot")

            def mutate():
                with Store(database) as store:
                    flow = PhotoFlow(store)
                    if path == "/api/demo-reading":
                        name = data.get("name")
                        if name not in {"j17-g1", "j17-r1", "j18-r2", "unreadable-r2"}:
                            raise ProjectError("invalid_demo", "Choose a known generated demonstration scene")
                        if public and (not ocr_allowed(request.state.workspace) or Path(database).stat().st_size > MAX_WORKSPACE_BYTES):
                            raise ProjectError("rate_limited", "Demo workspace limit reached; wait or restore the sample")
                        content = (STATIC.parent.parent / "fixtures/photos/generated" / (name + ".jpg")).read_bytes()
                        return flow.capture(project, snapshot, content, tick=data.get("time"),
                                            input_kind="synthetic_test_image", reviewed_scene=name)
                    if path == "/api/capture":
                        if public and not ocr_allowed(request.state.workspace):
                            raise ProjectError("rate_limited", "Too many photos in one minute; wait a moment and try again")
                        if public and Path(database).stat().st_size > MAX_WORKSPACE_BYTES:
                            raise ProjectError("workspace_full", "This workspace is full; start a new project or restore the sample")
                        encoded = required(data, "image") if not isinstance(data.get("image"), str) else data["image"]
                        if len(encoded) > ((MAX_BYTES + 2) // 3) * 4:
                            raise ProjectError("too_large", "Choose an image under 12 MB")
                        try:
                            content = base64.b64decode(encoded, validate=True)
                        except (binascii.Error, ValueError) as exc:
                            raise ProjectError("invalid_image", "The image upload is incomplete") from exc
                        with OCR_SLOTS:
                            captured = flow.capture(project, snapshot, content, crop=data.get("crop"),
                                                    checked_station=data.get("checked_station"), tick=data.get("time"),
                                                    input_kind=data.get("input_kind", "uploaded_image"))
                        if captured.get("ocr_elapsed_ms") is not None:
                            metrics["ocr_ms"].append(float(captured["ocr_elapsed_ms"]))
                        return captured
                    return flow.apply(project, snapshot, required(data, "capture_id"), replay=path == "/api/replay")

            return JSONResponse(await asyncio.to_thread(mutate))
        except (ValueError, OSError, sqlite3.Error) as exc:
            code = getattr(exc, "code", "invalid_input")
            status = (404 if code.startswith("missing_") else 413 if code == "too_large"
                      else 429 if code in ("rate_limited", "ai_rate_limited", "locked") else
                      401 if code in ("bad_credentials", "sign_in_required") else
                      409 if code == "account_exists" else
                      503 if code == "ai_not_connected" else
                      502 if code.startswith("ai_") and code != "ai_empty" else 400)
            return JSONResponse({"error": {"code": code, "message": str(exc)}}, status_code=status)
        except Exception as exc:  # never answer a browser with an HTML traceback page
            import logging
            logging.getLogger("kitproof").exception("Unexpected error on %s", request.url.path)
            return JSONResponse({"error": {"code": "internal_error",
                                           "message": f"KitProof could not finish this request ({type(exc).__name__}). Nothing was saved."}},
                                status_code=500)

    async def auth(request, path, data):
        def fail_fast():
            if not allowed(auth_history, client_ip(request), 30, window=600):
                raise AccountError("rate_limited", "Too many sign-in attempts from this network; wait a few minutes")
        account = getattr(request.state, "account", None)
        if path == "/api/auth/signup":
            fail_fast()
            key, record = await asyncio.to_thread(accounts.create, data.get("email"), data.get("password"), data.get("name", ""))
            # Keep what the visitor did as a guest: their sample copy becomes the account's workspace.
            guest = workspace_path(request.state.workspace)
            await asyncio.to_thread(save_account_workspace, record["workspace"], guest if guest.exists() else template)
            response = JSONResponse({"account": Accounts.public(record)})
            return session_cookie(response, request, accounts.issue(key, record))
        if path == "/api/auth/login":
            fail_fast()
            key, record = await asyncio.to_thread(accounts.authenticate, data.get("email"), data.get("password"))
            response = JSONResponse({"account": Accounts.public(record)})
            return session_cookie(response, request, accounts.issue(key, record))
        if path == "/api/auth/logout":
            return session_cookie(JSONResponse({"status": "signed_out"}), request, None)
        if not account:
            raise AccountError("sign_in_required", "Sign in first")
        key, record = account
        if path == "/api/auth/logout-all":
            await asyncio.to_thread(accounts.revoke_sessions, key)
            return session_cookie(JSONResponse({"status": "signed_out_everywhere"}), request, None)
        if path == "/api/auth/password":
            updated = await asyncio.to_thread(accounts.change_password, key, data.get("current"), data.get("new"))
            response = JSONResponse({"status": "password_changed", "account": Accounts.public(updated)})
            return session_cookie(response, request, accounts.issue(key, updated))
        if path == "/api/auth/delete":
            removed = await asyncio.to_thread(accounts.delete, key, data.get("password"))
            for suffix in ("", "-wal", "-shm"):
                Path(str(workspace_path(removed["workspace"])) + suffix).unlink(missing_ok=True)
            return session_cookie(JSONResponse({"status": "deleted"}), request, None)
        raise ProjectError("missing_route", "Unknown account action")

    async def ai(request, path, data, database):
        key = request.state.workspace if public else "local"
        if not assistant.token():
            raise assistant.AssistantError("ai_not_connected", "Add a Hugging Face token (HF_TOKEN) to enable model features")
        if not allowed(ai_history, key, AI_PER_MINUTE):
            raise ProjectError("rate_limited", "Too many model requests in one minute; wait a moment")
        project = required(data, "project")
        if path == "/api/ai/crosscheck":
            capture_id = required(data, "capture_id")

            def crop():
                with Store(database) as store:
                    capture = PhotoFlow(store).get(project, capture_id)
                    asset = store.resolve(project, capture["crop_ref"])
                    return capture, base64.b64decode(asset["content_base64"])
            capture, image = await asyncio.to_thread(crop)
            result = await asyncio.to_thread(assistant.cross_check, image, capture["classification"])
            metrics["model_ms"].append(result["elapsed_ms"])
            return JSONResponse(dict(result, capture_id=capture_id))
        snapshot = required(data, "snapshot")

        def facts():
            with Store(database) as store:
                assessment = store.assess(project, snapshot)
                payload = store.load(project, snapshot)
            labels = {"C": "Item C kit", "RA": "A rail", "RB": "B rail"} if demo_data and project == demo_data["project"] else {}
            return assistant.plan_facts(assessment, payload, labels)
        plan = await asyncio.to_thread(facts)
        if path == "/api/ai/briefing":
            cache_key = (key, project, snapshot)
            cached = ai_cache.get(cache_key)
            if cached and time.time() - cached[0] < 600 and not data.get("refresh"):
                return JSONResponse(dict(cached[1], cached=True))
            result = await asyncio.to_thread(assistant.briefing, plan)
            metrics["model_ms"].append(result["elapsed_ms"])
            result.update(project=project, snapshot=snapshot)
            ai_cache[cache_key] = (time.time(), result)
            if len(ai_cache) > 500:
                ai_cache.pop(next(iter(ai_cache)))
            return JSONResponse(result)
        if path == "/api/ai/ask":
            result = await asyncio.to_thread(assistant.ask, plan, data.get("question"))
            metrics["model_ms"].append(result["elapsed_ms"])
            return JSONResponse(dict(result, project=project, snapshot=snapshot))
        raise ProjectError("missing_route", "Unknown model action")

    async def page(request):
        if request.url.path.startswith("/fonts/"):
            font = request.path_params.get("name", "")
            if font not in FONTS:
                return JSONResponse({"error": {"code": "missing_font", "message": "Font not found"}}, status_code=404)
            return Response((STATIC / "fonts" / font).read_bytes(), media_type="font/woff2",
                            headers={"Cache-Control": "public, max-age=604800, immutable"})
        name = {"/": "index.html", "/capture": "index.html", "/print": "print.html",
                "/labels": "labels.html", "/app.css": "app.css", "/field.css": "field.css", "/app.js": "app.js",
                "/print.js": "print.js", "/login": "login.html", "/login.js": "login.js",
                "/checklist": "checklist.html", "/checklist.js": "checklist.js",
                "/manifest.webmanifest": "manifest.webmanifest", "/sw.js": "sw.js", "/icon.svg": "icon.svg",
                "/field-kit": "field-kit.html", "/field-kit.js": "field-kit.js",
                "/welcome": "welcome.html", "/welcome.css": "welcome.css", "/welcome.js": "welcome.js",
                "/studio.css": "studio.css", **{"/" + image: image for image in PAGE_IMAGES}}[request.url.path]
        mime = ("font/woff2" if name.endswith("woff2") else "text/css" if name.endswith("css")
                else "text/javascript" if name.endswith("js") else "application/manifest+json" if name.endswith("webmanifest")
                else "image/svg+xml" if name.endswith("svg") else "image/jpeg" if name.endswith("jpg") else "image/webp" if name.endswith("webp") else "text/html")
        headers = {"Service-Worker-Allowed": "/"} if name == "sw.js" else {}
        return Response((STATIC / name).read_bytes(), media_type=mime, headers=headers)

    routes = [Route(path, api, methods=methods) for path, methods in (
        ("/api/state", ["GET"]), ("/api/source", ["GET"]), ("/api/asset", ["GET"]),
        ("/api/sample-photo", ["GET"]), ("/api/records-template", ["GET"]), ("/api/import", ["POST"]),
        ("/api/change", ["GET"]), ("/api/capture", ["POST"]), ("/api/demo-reading", ["POST"]),
        ("/api/observe", ["POST"]), ("/api/replay", ["POST"]),
        ("/api/timeline", ["GET"]), ("/api/simulate", ["GET"]), ("/api/audit-pack", ["GET"]),
        ("/api/reset", ["POST"]), ("/api/auth/me", ["GET"]),
        ("/api/reconcile", ["GET"]), ("/api/checks", ["GET"]), ("/api/simulate-priority", ["GET"]),
        ("/api/evaluation", ["GET"]), ("/api/system", ["GET"]),
        ("/api/event", ["POST"]), ("/api/checks/update", ["POST"]),
        ("/api/settings", ["GET", "POST"]), ("/api/real-photos", ["GET"]),
        ("/api/field-kit/qr", ["GET"]), ("/api/field-trials", ["GET"]), ("/api/field-trials.csv", ["GET"]),
        ("/api/field-test/start", ["POST"]), ("/api/field-trial", ["POST"]),
        *((p, ["POST"]) for p in ("/api/auth/signup", "/api/auth/login", "/api/auth/logout",
                                   "/api/auth/logout-all", "/api/auth/password", "/api/auth/delete",
                                   "/api/ai/briefing", "/api/ai/ask", "/api/ai/crosscheck")))]
    routes += [Route(path, page) for path in ("/", "/capture", "/print", "/labels", "/app.css", "/field.css", "/app.js", "/print.js", "/fonts/{name}", "/login", "/login.js",
                                              "/checklist", "/checklist.js",
                                              "/manifest.webmanifest", "/sw.js", "/icon.svg",
                                              "/field-kit", "/field-kit.js", "/welcome", "/welcome.css", "/welcome.js", "/studio.css",
                                              *("/" + image for image in PAGE_IMAGES))]
    routes += [Route("/health", lambda request: JSONResponse({"status": "ok"}))]
    # A callable MCP server for judges and agents: same tools as stdio, on a sample copy.
    mcp_state = {"app": None, "active": 0, "factory": None}
    if public:
        try:
            from mcp.server.transport_security import TransportSecuritySettings
            from .mcp_server import build_server
            mcp_db = template.parent / "mcp-sample.sqlite3"
            if not mcp_db.exists():
                shutil.copyfile(template, mcp_db)

            def make_mcp():
                return build_server(str(mcp_db)).streamable_http_app(
                    streamable_http_path="/mcp", stateless_http=True, json_response=True,
                    transport_security=TransportSecuritySettings(enable_dns_rebinding_protection=False))
            make_mcp()  # fail at startup, not on first call, if the SDK is unusable
            mcp_state["factory"] = make_mcp
        except Exception:  # MCP is optional for the web app; never block startup on it
            import logging
            logging.getLogger("kitproof").exception("Remote MCP endpoint unavailable")

    class MCPProxy:
        """ASGI hand-off to the MCP app whose session manager is running."""

        async def __call__(self, scope, receive, send):
            target = mcp_state["app"]
            if target is None:
                response = JSONResponse({"error": {"code": "mcp_unavailable",
                                                   "message": "The MCP endpoint is not running"}}, status_code=503)
                return await response(scope, receive, send)
            await target(scope, receive, send)

    if mcp_state["factory"]:
        routes.append(Route("/mcp", endpoint=MCPProxy(), methods=["GET", "POST", "DELETE"]))

    @contextlib.asynccontextmanager
    async def lifespan(_app):
        if mcp_state["factory"] and mcp_state["active"] == 0:
            target = mcp_state["factory"]()
            async with target.router.lifespan_context(target):
                mcp_state["app"], mcp_state["active"] = target, 1
                try:
                    yield
                finally:
                    mcp_state["app"], mcp_state["active"] = None, 0
        else:
            mcp_state["active"] += 1 if mcp_state["factory"] else 0
            try:
                yield
            finally:
                if mcp_state["factory"]:
                    mcp_state["active"] = max(0, mcp_state["active"] - 1)

    app = Starlette(routes=routes, lifespan=lifespan)
    app.state.pairing_token = token
    app.state.database = str(database)

    async def paired(request, call_next):
        if request.url.path == "/health":
            return await call_next(request)
        if public and request.url.path == "/mcp":
            # No cookies or visitor data are involved; the MCP copy is a shared read-mostly sample.
            response = await call_next(request)
            response.headers["Cache-Control"] = "no-store"
            return response
        if public and request.method in ("GET", "HEAD") and (
                request.url.path in LANDING or request.url.path.startswith("/fonts/")):
            # The landing page is the same for everyone. With no cookie and no workspace the CDN
            # can keep a copy, which it drops on the next deployment.
            response = secure_headers(request, await call_next(request))
            if response.status_code == 200 and not request.url.path.startswith("/fonts/"):
                browser_seconds = 86400 if request.url.path[1:] in PAGE_IMAGES else 0
                response.headers["Cache-Control"] = f"public, max-age={browser_seconds}, s-maxage=31536000"
            return response
        if public:
            if request.method == "POST":
                origin = request.headers.get("origin")
                if not origin or urlsplit(origin).netloc != request.headers.get("host"):
                    return JSONResponse({"error": {"code": "wrong_origin", "message": "Use the KitProof page"}}, status_code=403)
            workspace = request.cookies.get("kitproof_workspace", "")
            fresh = not WORKSPACE.fullmatch(workspace)
            if fresh:
                workspace = "g-" + secrets.token_urlsafe(24)
            account = None
            session = request.cookies.get("kitproof_session")
            if session:
                try:
                    account = await asyncio.to_thread(accounts.read, session)
                except Exception:  # storage hiccup: treat as signed out rather than failing the page
                    account = None
            request.state.account = account
            static = request.url.path.startswith("/fonts/") or request.url.path.endswith((".css", ".js", ".jpg", ".webp"))
            if account and not request.url.path.startswith("/api/auth/"):
                request.state.workspace = account[1]["workspace"]
                request.state.database = None if static else await asyncio.to_thread(
                    open_account_workspace, account[1]["workspace"], check_remote=request.url.path == "/api/state")
            else:
                # Guests are saved durably too: on a serverless host the next request can
                # reach another instance, which must find the same guest workspace.
                request.state.workspace = workspace
                request.state.database = None if static else await asyncio.to_thread(
                    open_account_workspace, workspace, check_remote=request.url.path == "/api/state")
            response = await call_next(request)
            if (request.method == "POST" and request.url.path in MUTATING
                    and response.status_code == 200 and not request.url.path.startswith("/api/auth/")):
                await asyncio.to_thread(save_account_workspace, request.state.workspace)
            if fresh:
                response.set_cookie("kitproof_workspace", workspace, httponly=True, samesite="lax",
                                    secure=request.headers.get("x-forwarded-proto", request.url.scheme) == "https",
                                    max_age=WORKSPACE_TTL)
            return secure_headers(request, response)
        supplied = request.query_params.get("token", "")
        if supplied and hmac.compare_digest(supplied, token) and request.method == "GET" and request.url.path == "/":
            response = RedirectResponse("/", status_code=303)
            response.set_cookie("kitproof_pair", token, httponly=True, samesite="strict", max_age=86400)
            return response
        if not hmac.compare_digest(request.cookies.get("kitproof_pair", ""), token):
            return JSONResponse({"error": {"code": "pairing_required", "message": "Open the paired link printed by the KitProof server"}}, status_code=401)
        if request.method == "POST":
            origin = request.headers.get("origin")
            if not origin or urlsplit(origin).netloc != request.headers.get("host"):
                return JSONResponse({"error": {"code": "wrong_origin", "message": "Use the paired KitProof page"}}, status_code=403)
        response = await call_next(request)
        return secure_headers(request, response)

    def secure_headers(request, response):
        if not request.url.path.startswith("/fonts/"):
            response.headers["Cache-Control"] = "no-store"
        response.headers.update({ "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; connect-src 'self'; font-src 'self'; frame-ancestors " + ("https://huggingface.co" if public else "'none'") + "; base-uri 'none'; form-action 'self'"})
        if public:
            del response.headers["X-Frame-Options"]
        return response

    app.add_middleware(BaseHTTPMiddleware, dispatch=paired)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts or (["*"] if public else ["localhost", "127.0.0.1", "[::1]", *local_addresses()]))
    return app


def main(argv=None):
    import uvicorn
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".kitproof/kitproof.sqlite3")
    parser.add_argument("--demo", action="store_true", help="Seed the explicitly synthetic two-hall replay")
    parser.add_argument("--host", default="127.0.0.1", help="Use 0.0.0.0 for a phone on the same trusted network")
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", 8765)))
    parser.add_argument("--public", action="store_true",
                        help="Hosted demonstration: no pairing, a private sample copy per browser")
    args = parser.parse_args(argv)
    if args.public:
        hosts = [h.strip() for h in os.environ.get("KITPROOF_ALLOWED_HOSTS", "*").split(",") if h.strip()]
        app = build_app(args.db, public=True, hosts=hosts)
        print(f"KitProof public demo on http://{args.host}:{args.port}/", flush=True)
        uvicorn.run(app, host=args.host, port=args.port, access_log=False, proxy_headers=True,
                    forwarded_allow_ips="*")
        return
    token = os.environ.get("KITPROOF_PAIRING_TOKEN") or secrets.token_urlsafe(24)
    app = build_app(args.db, token=token, demo=args.demo, hosts=["localhost", "127.0.0.1", "[::1]", *local_addresses(), args.host])
    print(f"KitProof: http://127.0.0.1:{args.port}/?token={token}", flush=True)
    if args.host == "0.0.0.0":
        for address in local_addresses():
            print(f"Phone: http://{address}:{args.port}/?token={token}", flush=True)
    uvicorn.run(app, host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()

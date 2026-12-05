"""Paired local phone upload, evidence board and printable staging sheet.

Run: python -m kitproof.web --demo
All decisions use Store, the same service called by the MCP tools.
"""
import argparse
import asyncio
import base64
import binascii
import hmac
import io
import json
import os
from pathlib import Path
import secrets
import socket
import sqlite3
import tempfile
import zipfile
from urllib.parse import urlsplit

from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, RedirectResponse, Response
from starlette.routing import Route

from .photos import MAX_BYTES, PhotoFlow, tesseract_command
from .import_csv import COLUMNS
from .seed import seed
from .store import ProjectError, Store

STATIC = Path(__file__).with_name("web_assets")
MAX_REQUEST = 17 * 1024 * 1024


def local_addresses():
    try:
        return sorted({ip for ip in socket.gethostbyname_ex(socket.gethostname())[2]
                       if not ip.startswith("127.")})
    except OSError:
        return []


def build_app(database=".kitproof/kitproof.sqlite3", *, token=None, demo=False, hosts=None):
    token = token or secrets.token_urlsafe(24)
    demo_data = seed(database) if demo else None
    with Store(database) as store:
        PhotoFlow(store)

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

    def state(query):
        with Store(database) as store:
            projects = [r[0] for r in store.db.execute("SELECT DISTINCT project FROM snapshots ORDER BY project")]
            project = query.get("project") or ("two-halls" if "two-halls" in projects else next(iter(projects), ""))
            rows = store.db.execute("SELECT snapshot_id FROM snapshots WHERE project=? ORDER BY rowid DESC LIMIT 100",
                                    (project,)).fetchall()
            snapshots = [r[0] for r in rows]
            selected = query.get("snapshot") or (demo_data["snapshots"]["b_only"]
                        if demo_data and project == demo_data["project"] else next(iter(snapshots), None))
            assessment = store.assess(project, selected) if selected else None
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
                    "ocr_available": bool(tesseract_command()), "demo": bool(demo_data and project == "two-halls")}

    async def api(request):
        try:
            path = request.url.path
            if path == "/api/state":
                return JSONResponse(await asyncio.to_thread(state, request.query_params))
            if path == "/api/sample-photo":
                name = request.query_params.get("name")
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
                    if path == "/api/capture":
                        encoded = required(data, "image") if not isinstance(data.get("image"), str) else data["image"]
                        if len(encoded) > ((MAX_BYTES + 2) // 3) * 4:
                            raise ProjectError("too_large", "Choose an image under 12 MB")
                        try:
                            content = base64.b64decode(encoded, validate=True)
                        except (binascii.Error, ValueError) as exc:
                            raise ProjectError("invalid_image", "The image upload is incomplete") from exc
                        return flow.capture(project, snapshot, content, crop=data.get("crop"),
                                            checked_station=data.get("checked_station"), tick=data.get("time"),
                                            input_kind=data.get("input_kind", "uploaded_image"))
                    return flow.apply(project, snapshot, required(data, "capture_id"), replay=path == "/api/replay")

            return JSONResponse(await asyncio.to_thread(mutate))
        except (ValueError, OSError, sqlite3.Error) as exc:
            code = getattr(exc, "code", "invalid_input")
            status = 404 if code.startswith("missing_") else 413 if code == "too_large" else 400
            return JSONResponse({"error": {"code": code, "message": str(exc)}}, status_code=status)

    async def page(request):
        name = {"/": "index.html", "/capture": "index.html", "/print": "print.html",
                "/labels": "labels.html", "/app.css": "app.css", "/app.js": "app.js",
                "/print.js": "print.js", "/fonts/source-sans-3.woff2": "fonts/source-sans-3.woff2"}[request.url.path]
        mime = "font/woff2" if name.endswith("woff2") else "text/css" if name.endswith("css") else "text/javascript" if name.endswith("js") else "text/html"
        return Response((STATIC / name).read_bytes(), media_type=mime)

    routes = [Route(path, api, methods=methods) for path, methods in (
        ("/api/state", ["GET"]), ("/api/source", ["GET"]), ("/api/asset", ["GET"]),
        ("/api/sample-photo", ["GET"]), ("/api/records-template", ["GET"]), ("/api/import", ["POST"]),
        ("/api/change", ["GET"]), ("/api/capture", ["POST"]),
        ("/api/observe", ["POST"]), ("/api/replay", ["POST"]))]
    routes += [Route(path, page) for path in ("/", "/capture", "/print", "/labels", "/app.css", "/app.js", "/print.js", "/fonts/source-sans-3.woff2")]
    routes += [Route("/health", lambda request: JSONResponse({"status": "ok"}))]
    app = Starlette(routes=routes)
    app.state.pairing_token = token
    app.state.database = str(database)

    async def paired(request, call_next):
        if request.url.path == "/health":
            return await call_next(request)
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
        response.headers.update({"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer", "X-Frame-Options": "DENY",
            "Content-Security-Policy": "default-src 'self'; img-src 'self' blob: data:; style-src 'self'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"})
        return response

    app.add_middleware(BaseHTTPMiddleware, dispatch=paired)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts or ["localhost", "127.0.0.1", "[::1]", *local_addresses()])
    return app


def main(argv=None):
    import uvicorn
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".kitproof/kitproof.sqlite3")
    parser.add_argument("--demo", action="store_true", help="Seed the explicitly synthetic two-hall replay")
    parser.add_argument("--host", default="127.0.0.1", help="Use 0.0.0.0 for a phone on the same trusted network")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args(argv)
    token = os.environ.get("KITPROOF_PAIRING_TOKEN") or secrets.token_urlsafe(24)
    app = build_app(args.db, token=token, demo=args.demo, hosts=["localhost", "127.0.0.1", "[::1]", *local_addresses(), args.host])
    print(f"KitProof: http://127.0.0.1:{args.port}/?token={token}", flush=True)
    if args.host == "0.0.0.0":
        for address in local_addresses():
            print(f"Phone: http://{address}:{args.port}/?token={token}", flush=True)
    uvicorn.run(app, host=args.host, port=args.port, access_log=False)


if __name__ == "__main__":
    main()

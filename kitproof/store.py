"""Project-scoped immutable evidence, event identities and content-addressed snapshots."""
import base64
import copy
import re
import hashlib
import json
import sqlite3
from pathlib import Path

from .import_csv import corroborate, read_project, time_value
from .tools import (SCHEMA_VERSION, assess_staging, observe_delivery, explain_change, simulate_check,
                    simulate_priority, ranked_checks, reconcile)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def spreadsheet_safe(value):
    """Neutralise spreadsheet formulas in exported cells (CSV/formula injection)."""
    text = "" if value is None else str(value)
    return "'" + text if text[:1] in ("=", "+", "-", "@", "\t", "\r") else text


class ProjectError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(self.path, timeout=10)
        self.db.row_factory = sqlite3.Row
        # WAL lets readers continue while one visitor saves a reading.
        try:
            self.db.execute("PRAGMA journal_mode=WAL")
        except sqlite3.DatabaseError:
            pass
        self.db.executescript('''
            PRAGMA foreign_keys=ON;
            PRAGMA busy_timeout=10000;
            CREATE TABLE IF NOT EXISTS sources (
                project TEXT NOT NULL, ref TEXT NOT NULL, metadata TEXT NOT NULL,
                content BLOB NOT NULL, PRIMARY KEY(project, ref));
            CREATE TABLE IF NOT EXISTS events (
                project TEXT NOT NULL, event_id TEXT NOT NULL, content TEXT NOT NULL,
                PRIMARY KEY(project, event_id));
            CREATE TABLE IF NOT EXISTS snapshots (
                project TEXT NOT NULL, snapshot_id TEXT NOT NULL, payload TEXT NOT NULL,
                PRIMARY KEY(project, snapshot_id));
            CREATE TABLE IF NOT EXISTS imports (
                project TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS field_trials (
                project TEXT NOT NULL, capture_id TEXT NOT NULL, payload TEXT NOT NULL,
                PRIMARY KEY(project, capture_id));
            CREATE TABLE IF NOT EXISTS project_settings (
                project TEXT PRIMARY KEY, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS check_tasks (
                project TEXT NOT NULL, check_key TEXT NOT NULL, payload TEXT NOT NULL,
                PRIMARY KEY(project, check_key));
        ''')

    def close(self):
        self.db.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def _event(self, project, event):
        event_id = event.get("event_id")
        if not event_id:
            raise ProjectError("invalid_event", "Each event needs a stable event_id")
        raw = canonical(event)
        previous = self.db.execute("SELECT content FROM events WHERE project=? AND event_id=?",
                                   (project, event_id)).fetchone()
        if previous and previous[0] != raw:
            raise ProjectError("event_conflict", f"Event {event_id} already has different content")
        self.db.execute("INSERT OR IGNORE INTO events VALUES (?, ?, ?)", (project, event_id, raw))

    def _source(self, project, ref, metadata, content):
        self.db.execute("INSERT OR IGNORE INTO sources VALUES (?, ?, ?, ?)",
                        (project, ref, canonical(metadata), content))

    def _save(self, project, payload):
        if not isinstance(project, str) or not project.strip():
            raise ProjectError("invalid_project", "A nonempty project ID is required")
        payload = copy.deepcopy(payload)
        for key in ("observations", "events", "reservations"):
            payload[key] = sorted({canonical(row): row for row in payload.get(key, [])}.values(),
                                  key=canonical)
        # Validate the entire decision before recording any event or snapshot.
        assess_staging(payload)
        for event in payload["observations"] + payload["events"]:
            # Store raw identity, not tally-derived properties which change with a revision.
            raw = {k: v for k, v in event.items()
                   if k not in {"contents_accepted", "acceptance_sources", "item_id", "source"}}
            self._event(project, raw)
        for ref in self._references(payload):
            if not self.db.execute("SELECT 1 FROM sources WHERE project=? AND ref=?", (project, ref)).fetchone():
                raise ProjectError("missing_source", f"Cannot resolve source {ref}")
        for key in ("tally", "slip", "reservations", "events", "observations"):
            for row in payload.get(key, []):
                source_row = self.resolve(project, row["source"]).get("row", {})
                fields = ({"event_id", "unit_id", "station", "image_hash", "time", "evidence_quality"}
                          if key == "observations" else set(row) - {"source", "hall"})
                if key in {"events", "reservations"}:
                    fields.add("hall")
                for field in fields:
                    if field in ("time", "effective_time") and source_row.get(field, "") != "":
                        try:
                            same = time_value(row.get(field), field) == time_value(source_row[field], field)
                        except ValueError:
                            same = False
                        if not same:
                            raise ProjectError("source_mismatch", f"{key}.{field} does not match its source row")
                        continue
                    if str(row.get(field) if row.get(field) is not None else "") != source_row.get(field, ""):
                        raise ProjectError("source_mismatch", f"{key}.{field} does not match its source row")
        text = canonical(payload)
        snapshot = "snap-" + hashlib.sha256(canonical({"project": project, "payload": payload}).encode()).hexdigest()
        self.db.execute("INSERT OR IGNORE INTO snapshots VALUES (?, ?, ?)", (project, snapshot, text))
        return snapshot

    @staticmethod
    def _references(payload):
        refs = set(payload.get("record_sources", []))
        for key in ("observations", "events", "reservations", "tally", "slip"):
            for row in payload.get(key, []):
                if not row.get("source"):
                    raise ProjectError("missing_source", f"A {key} row has no source")
                refs.add(row["source"])
                refs.update(row.get("acceptance_sources", []))
        return refs

    def import_csv(self, project, directory):
        payload, sources, assets = read_project(directory)
        with self.db:
            previous = self.db.execute("SELECT payload FROM imports WHERE project=?", (project,)).fetchone()
            if previous:
                previous = json.loads(previous[0])
                owners = {(r["unit_id"], r["hall"]) for r in payload["reservations"]}
                if any((r["unit_id"], r["hall"]) not in owners for r in previous["reservations"]):
                    raise ProjectError("missing_reservation", "A confirmed reservation cannot disappear in a reimport")
                event_ids = {e["event_id"] for e in payload["events"]}
                if any(e["event_id"] not in event_ids for e in previous["events"]):
                    raise ProjectError("missing_event", "Retain the stock event history when importing a revision")
            for ref, source in sources.items():
                metadata = {k: v for k, v in source.items() if k != "file_bytes"}
                self._source(project, ref, metadata, source["file_bytes"])
            for ref, (name, content) in assets.items():
                self._source(project, ref, {"kind": "asset", "file": name,
                                          "file_hash": hashlib.sha256(content).hexdigest()}, content)
            snapshot = self._save(project, payload)
            self.db.execute("INSERT OR REPLACE INTO imports VALUES (?, ?)", (project, canonical(payload)))
            return snapshot

    def save(self, project, payload):
        """Save a revision assembled by a trusted importer; all sources must exist."""
        with self.db:
            return self._save(project, corroborate(payload))

    def register_asset(self, project, name, content):
        """Archive bytes from a trusted local importer; callers validate image uploads."""
        digest = hashlib.sha256(content).hexdigest()
        ref = "asset:" + digest
        with self.db:
            self._source(project, ref, {"kind": "asset", "file": Path(name).name,
                                       "file_hash": digest}, content)
        return ref

    def register_observation(self, project, observation, asset_path, *, provenance=None):
        """Local upload adapter for Member 3. Archive a permissioned crop, then observe it.

        This method does no OCR. The caller supplies an honest extracted reading.
        """
        content = Path(asset_path).read_bytes()
        digest = hashlib.sha256(content).hexdigest()
        if observation.get("image_hash") != digest:
            raise ProjectError("source_mismatch", "image_hash must match the uploaded crop bytes")
        row = {key: "" if value is None else str(value) for key, value in observation.items() if key != "source"}
        raw = canonical(row if provenance is None else {"reading": row, "provenance": provenance}).encode()
        ref = "observation:" + hashlib.sha256(raw).hexdigest()
        with self.db:
            self._source(project, "asset:" + digest,
                         {"kind": "asset", "file": Path(asset_path).name, "file_hash": digest}, content)
            self._source(project, ref, {"kind": "observation", "row": row,
                         "file_hash": hashlib.sha256(raw).hexdigest(), "asset_ref": "asset:" + digest,
                         **({"provenance": provenance} if provenance is not None else {})}, raw)
        return dict(observation, source=ref)

    def load(self, project, snapshot):
        row = self.db.execute("SELECT payload FROM snapshots WHERE project=? AND snapshot_id=?",
                              (project, snapshot)).fetchone()
        if row is None:
            raise ProjectError("missing_snapshot", "Snapshot not found in this project")
        return json.loads(row[0])

    def resolve(self, project, reference):
        row = self.db.execute("SELECT metadata, content FROM sources WHERE project=? AND ref=?",
                              (project, reference)).fetchone()
        if row is None:
            raise ProjectError("missing_source", "Source not found in this project")
        metadata = json.loads(row[0])
        content = row[1]
        if hashlib.sha256(content).hexdigest() != metadata["file_hash"]:
            raise ProjectError("source_corrupt", "Stored source hash does not match")
        result = dict(metadata, project=project, reference=reference, schema_version=SCHEMA_VERSION)
        result["confidence"] = {"score": 100, "scale": "0-100", "kind": "source_integrity",
                                "calibrated_probability": False,
                                "definition": "The archived bytes match the cited SHA-256; this is not a claim that the source is true"}
        if metadata["kind"] == "asset":
            result["content_base64"] = base64.b64encode(content).decode("ascii")
        return result

    def assess(self, project, snapshot, requested_packages=None):
        payload = self.load(project, snapshot)
        if requested_packages is not None:
            if (not requested_packages or len(set(requested_packages)) != len(requested_packages)
                    or set(requested_packages) - payload["requirements"].keys()):
                raise ProjectError("invalid_packages", "Request distinct known hall/package IDs")
            payload["requirements"] = {h: payload["requirements"][h] for h in requested_packages}
        ticks = [o["time"] for o in payload.get("observations", []) + payload.get("events", [])]
        for ref in self._references(payload):
            value = self.resolve(project, ref).get("row", {}).get("effective_time")
            if value is not None:
                ticks.append(time_value(value, "effective_time"))
        return dict(assess_staging(payload), project=project, snapshot=snapshot,
                    mode="advisory", evidence_mode="recorded_observations",
                    as_of_time=max(ticks, default=0), requested_packages=requested_packages,
                    revisions=payload.get("revisions", {}), source_references=sorted(self._references(payload)))

    def observe(self, project, snapshot, observation):
        payload = self.load(project, snapshot)
        if not isinstance(observation, dict):
            raise ProjectError("invalid_observation", "Observation must be a JSON object")
        required = {"event_id", "unit_id", "station", "image_hash", "time", "evidence_quality", "source"}
        if not required.issubset(observation) or set(observation) - required:
            raise ProjectError("invalid_observation", "Use the documented observation fields; acceptance comes from the tally")
        if not observation["event_id"] or not observation["station"] or not observation["image_hash"]:
            raise ProjectError("invalid_observation", "event_id, station and image_hash must be nonempty")
        source = self.resolve(project, observation["source"])
        row = source.get("row", {})
        for field in ("event_id", "station", "image_hash", "unit_id", "evidence_quality"):
            if row.get(field, "") != (observation[field] or ""):
                raise ProjectError("source_mismatch", f"Observation {field} does not match its source row")
        try:
            same_time = time_value(observation["time"]) == time_value(row.get("time", ""))
        except ValueError:
            same_time = False
        if type(observation["time"]) is not int or not same_time:
            raise ProjectError("source_mismatch", "Observation time does not match its source row")
        payload["observations"].append(observation)
        payload = corroborate(payload)
        with self.db:
            new_snapshot = self._save(project, payload)
        return dict(observe_delivery(self.load(project, new_snapshot)), project=project,
                    snapshot=new_snapshot, evidence_mode="recorded_observations")

    def compare(self, project, old_snapshot, new_snapshot):
        old = self.load(project, old_snapshot)
        new = self.load(project, new_snapshot)
        result = explain_change(old, new)
        before = {f["unit_id"]: f for f in result["before"]["findings"]}
        after = {f["unit_id"]: f for f in result["after"]["findings"]}
        changed = [unit for unit in sorted(before.keys() | after.keys()) if before.get(unit) != after.get(unit)]
        return dict(result, project=project, old_snapshot=old_snapshot, new_snapshot=new_snapshot,
                    changed_findings=changed,
                    cited_sources=sorted(self._references(old) | self._references(new)))

    def simulate(self, project, snapshot, unit_id):
        """Hypothetical plan if one pending check passed. Nothing is written."""
        return dict(simulate_check(self.load(project, snapshot), unit_id), project=project, snapshot=snapshot)

    def timeline(self, project, limit=40):
        """Saved plans oldest first, each with the crews it could promise."""
        rows = self.db.execute("SELECT snapshot_id FROM snapshots WHERE project=? ORDER BY rowid DESC LIMIT ?",
                               (project, limit)).fetchall()
        # A photo reading records the plan it was applied to; that plan is its parent.
        parents = {}
        try:
            for capture, child in self.db.execute(
                    "SELECT c.payload, a.snapshot FROM photo_applications a JOIN photo_captures c "
                    "ON c.project=a.project AND c.capture_id=a.capture_id WHERE a.project=?", (project,)):
                base = json.loads(capture).get("base_snapshot")
                if base and base != child:
                    parents.setdefault(child, base)
        except sqlite3.OperationalError:
            pass  # no photo tables yet: every plan came from an import or a trusted save
        entries = []
        for (snapshot,) in reversed(rows):
            assessment = self.assess(project, snapshot)
            entries.append({"snapshot": snapshot, "parent": parents.get(snapshot),
                            "origin": "photo_reading" if snapshot in parents else "records",
                            "promised_halls": assessment["proposal"]["promised_halls"],
                            "tied_plans": assessment["tied_plans"],
                            "verified_units": len(assessment["eligible_units"]),
                            "tracked_units": len(assessment["findings"]),
                            "open_checks": len(assessment["review_requests"]),
                            "evidence_completeness": assessment["confidence"]["score"],
                            "as_of_time": assessment["as_of_time"]})
        return {"project": project, "schema_version": SCHEMA_VERSION, "entries": entries}

    def audit_pack(self, project, snapshot):
        """A self-verifying zip: the plan, the pick list and every cited source with its SHA-256."""
        import csv
        import io
        import zipfile
        assessment = self.assess(project, snapshot)
        output = io.BytesIO()
        manifest = io.StringIO()
        writer = csv.writer(manifest)
        writer.writerow(["reference", "kind", "file", "sha256", "path"])
        with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
            for index, ref in enumerate(assessment["source_references"]):
                row = self.db.execute("SELECT metadata, content FROM sources WHERE project=? AND ref=?",
                                      (project, ref)).fetchone()
                metadata, content = json.loads(row[0]), row[1]
                digest = hashlib.sha256(content).hexdigest()
                if digest != metadata["file_hash"]:
                    raise ProjectError("source_corrupt", f"Stored source {ref} no longer matches its hash")
                kind = metadata.get("kind", "record")
                extension = (".png" if content.startswith(b"\x89PNG") else ".jpg" if content.startswith(b"\xff\xd8")
                             else ".json" if kind == "observation" else Path(metadata.get("file", "")).suffix or ".bin")
                path = f"sources/{index:03d}-{kind}{extension}"
                archive.writestr(path, content)
                writer.writerow([spreadsheet_safe(v) for v in (ref, kind, metadata.get("file", ""), digest, path)])
                asset = metadata.get("asset_ref")
                if asset and asset not in assessment["source_references"]:
                    crop = self.db.execute("SELECT content FROM sources WHERE project=? AND ref=?",
                                           (project, asset)).fetchone()
                    if crop:
                        crop_path = f"sources/{index:03d}-crop.png"
                        archive.writestr(crop_path, crop[0])
                        writer.writerow([asset, "asset", "crop.png", hashlib.sha256(crop[0]).hexdigest(), crop_path])
            picks = io.StringIO()
            pick_writer = csv.writer(picks)
            pick_writer.writerow(["crew", "physical_unit", "project_item", "rack", "evidence"])
            for hall, info in sorted(assessment["halls"].items()):
                for pick in info["picks"]:
                    pick_writer.writerow([spreadsheet_safe(v) for v in (hall, pick["unit_id"], pick["item_id"],
                                                                    pick["station"], " ".join(pick["evidence"]))])
            archive.writestr("pick-list.csv", picks.getvalue())
            archive.writestr("manifest.csv", manifest.getvalue())
            archive.writestr("plan.json", json.dumps(assessment, indent=2, sort_keys=True))
            archive.writestr("VERIFY.txt",
                "KitProof audit pack - advisory staging proposal, not a reservation.\n"
                f"Project: {project}\nSaved plan: {snapshot}\n"
                f"Crews with a complete kit: {', '.join(assessment['proposal']['promised_halls']) or 'none'}\n\n"
                "Every file under sources/ is listed in manifest.csv with its SHA-256.\n"
                "Recompute each hash (for example: sha256sum sources/*) and compare it with the manifest\n"
                "to confirm that the evidence behind each pick is unchanged.\n")
        return output.getvalue()

    EVENT_TYPES = {"issued", "quarantined", "released", "transferred", "reserved"}
    STATION = re.compile(r"[A-Z][A-Z0-9-]{0,7}\Z")

    def record_event(self, project, snapshot, event_type, unit_id, hall=None, note="", *, now=None):
        """Record a floor event (issue, hold, release, transfer, reservation) as a new snapshot.

        The event gets its own archived source row, so it is cited like any imported
        record. Newer events win; a reservation that conflicts with an existing owner
        is refused by the same decision rules that validate every snapshot.
        """
        payload = self.load(project, snapshot)
        if event_type not in self.EVENT_TYPES:
            raise ProjectError("invalid_event", "Choose issued, quarantined, released, transferred or reserved")
        known = ({r["unit_id"] for r in payload.get("tally", []) + (payload.get("slip") or [])}
                 | {o["unit_id"] for o in payload.get("observations", []) if o.get("unit_id")})
        if not isinstance(unit_id, str) or unit_id not in known:
            raise ProjectError("unknown_unit", "Choose a physical unit that appears in this project's records")
        hall = (hall or "").strip().upper() or None if isinstance(hall, (str, type(None))) else None
        if event_type == "reserved":
            if hall not in payload.get("requirements", {}):
                raise ProjectError("invalid_crew", "Reserve the unit for one of this project's crews")
        elif event_type == "transferred":
            if not hall or not self.STATION.fullmatch(hall):
                raise ProjectError("invalid_station", "Give the rack the unit moved to, such as R3")
        else:
            hall = None
        note = (note or "").strip()[:200] if isinstance(note, str) else ""
        ticks = [o["time"] for o in payload.get("observations", []) + payload.get("events", [])]
        tick = int(now) if now is not None else self.assess(project, snapshot)["as_of_time"] + 1
        tick = max([tick] + [t + 1 for t in ticks])
        row = {"event_id": "", "type": event_type, "unit_id": unit_id, "time": str(tick), "hall": hall or ""}
        row["event_id"] = "floor-" + hashlib.sha256(canonical(dict(row, note=note, base=snapshot)).encode()).hexdigest()[:20]
        raw = canonical({"row": dict(row, note=note), "entered_by": "floor"}).encode()
        ref = "operator:" + hashlib.sha256(raw).hexdigest()
        event = {"event_id": row["event_id"], "type": event_type, "unit_id": unit_id, "time": tick,
                 "hall": hall, "source": ref}
        payload["events"] = payload.get("events", []) + [event]
        try:
            assess_staging(payload)
        except ValueError as exc:
            raise ProjectError("event_conflict", str(exc)) from exc
        with self.db:
            self._source(project, ref, {"kind": "operator_event", "file": "floor entry",
                                        "row": dict(row, note=note),
                                        "file_hash": hashlib.sha256(raw).hexdigest()}, raw)
            new_snapshot = self._save(project, corroborate(payload))
        return {"snapshot": new_snapshot, "event": event, "source": ref,
                "assessment": self.assess(project, new_snapshot),
                "change": self.compare(project, snapshot, new_snapshot)}

    def reconcile(self, project, snapshot):
        return dict(reconcile(self.load(project, snapshot), self.assess(project, snapshot)),
                    project=project, snapshot=snapshot)

    def simulate_order(self, project, snapshot, order):
        return dict(simulate_priority(self.load(project, snapshot), order), project=project, snapshot=snapshot)

    TASK_STATUS = {"open", "in_progress", "done", "cannot_find"}

    def checks(self, project, snapshot):
        """Pending checks, most useful first, with the storekeeper's progress notes."""
        tasks = {row[0]: json.loads(row[1]) for row in self.db.execute(
            "SELECT check_key, payload FROM check_tasks WHERE project=?", (project,))}
        out = []
        for rank, check in enumerate(ranked_checks(self.load(project, snapshot)), 1):
            key = check.get("unit_id") or check.get("source") or f"check-{rank}"
            out.append(dict(check, key=key, rank=rank,
                            task=tasks.get(key, {"status": "open", "assignee": "", "note": "", "updated_at": None})))
        return {"project": project, "snapshot": snapshot, "checks": out,
                "note": "Marking a check done records the handoff. Only a new photo or record changes the plan."}

    def update_check(self, project, key, status, assignee="", note="", *, now=None):
        if not isinstance(key, str) or not 0 < len(key) <= 200:
            raise ProjectError("invalid_check", "Choose a check")
        if status not in self.TASK_STATUS:
            raise ProjectError("invalid_status", "Use open, in_progress, done or cannot_find")
        clean = lambda v, n: (v or "").strip()[:n] if isinstance(v, str) else ""
        task = {"status": status, "assignee": clean(assignee, 60), "note": clean(note, 300),
                "updated_at": int(now if now is not None else __import__("time").time())}
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO check_tasks VALUES (?, ?, ?)", (project, key, canonical(task)))
        return task

    def settings(self, project):
        row = self.db.execute("SELECT payload FROM project_settings WHERE project=?", (project,)).fetchone()
        saved = json.loads(row[0]) if row else {}
        return {"unit_masks": saved.get("unit_masks", ""), "station_masks": saved.get("station_masks", "")}

    def save_settings(self, project, unit_masks="", station_masks=""):
        from .photos import mask_pattern
        clean = {}
        for key, value in (("unit_masks", unit_masks), ("station_masks", station_masks)):
            value = (value or "").strip() if isinstance(value, str) else ""
            if value:
                mask_pattern(value)  # validates; raises ProjectError on a bad mask
            clean[key] = value
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO project_settings VALUES (?, ?)", (project, canonical(clean)))
        return clean

    def label_context(self, project, snapshot):
        """What a photo of this project may legitimately show: its own unit IDs and racks."""
        payload = self.load(project, snapshot)
        units = ({r["unit_id"] for r in payload.get("tally", []) + (payload.get("slip") or []) if r.get("unit_id")}
                 | {o["unit_id"] for o in payload.get("observations", []) if o.get("unit_id")})
        stations = {o["station"] for o in payload.get("observations", []) if o.get("station")}
        stations |= {e["hall"] for e in payload.get("events", []) if e.get("type") == "transferred" and e.get("hall")}
        return dict(self.settings(project), known_units=sorted(units), known_stations=sorted(stations))

    TRIAL_CONDITIONS = {
        "light": {"daylight", "indoor", "dim", "glare"},
        "distance": {"close", "arm", "far"},
        "angle": {"straight", "angled", "steep"},
        "label": {"clean", "creased", "partly_covered", "dirty"},
    }

    def record_trial(self, project, capture_id, truth_unit, truth_rack, conditions=None, device="", *, now=None):
        """Score one real photo against what the person said the label and rack card show.

        The truth is entered before the reading is shown. The trial records the reading
        as it was; it never edits the reading or the plan.
        """
        row = self.db.execute("SELECT payload FROM photo_captures WHERE project=? AND capture_id=?",
                              (project, capture_id)).fetchone()
        if row is None:
            raise ProjectError("missing_capture", "Capture not found in this project")
        capture = json.loads(row[0])
        clean = lambda v: (v or "").strip()[:40] if isinstance(v, str) else ""
        truth_unit, truth_rack = clean(truth_unit), clean(truth_rack).upper()
        if not truth_unit:
            raise ProjectError("invalid_trial", "Say which carton label is in the photo")
        conditions = conditions if isinstance(conditions, dict) else {}
        chosen = {}
        for key, allowed in self.TRIAL_CONDITIONS.items():
            value = conditions.get(key)
            if value not in (None, ""):
                if value not in allowed:
                    raise ProjectError("invalid_trial", f"Unknown {key}: choose {', '.join(sorted(allowed))}")
                chosen[key] = value
        c = capture["classification"]
        # Without a rack the reading counts no stock, but the carton text was still read:
        # score the single candidate so "carton right, rack missing" and misreads both show.
        candidates = c.get("unit_candidates") or []
        read_unit = c.get("unit_id") or (candidates[0] if len(candidates) == 1 else None)
        read_rack = c.get("station")
        same = lambda a, b: bool(a) and bool(b) and a.upper() == b.upper()
        if read_unit is None:
            outcome = "abstained"
        elif not same(read_unit, truth_unit):
            outcome = "wrong_unit"
        elif truth_rack and read_rack and not same(read_rack, truth_rack):
            outcome = "wrong_rack"
        elif truth_rack and not read_rack:
            outcome = "unit_only"
        else:
            outcome = "correct"
        provenance = capture.get("provenance", {})
        trial = {"capture_id": capture_id, "truth_unit": truth_unit, "truth_rack": truth_rack or None,
                 "read_unit": read_unit, "read_rack": read_rack, "quality": c.get("evidence_quality"),
                 "candidates": c.get("unit_candidates", []), "outcome": outcome, "conditions": chosen,
                 "device": clean(device), "ocr_ms": capture.get("ocr_elapsed_ms"),
                 "code_read": any(w.get("kind") in ("qr", "barcode") for w in provenance.get("words", [])),
                 "photo_dimensions": provenance.get("photo_dimensions"),
                 "recorded_at": int(now if now is not None else __import__("time").time())}
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO field_trials VALUES (?, ?, ?)",
                            (project, capture_id, canonical(trial)))
        return trial

    def trials(self, project):
        rows = [json.loads(r[0]) for r in self.db.execute(
            "SELECT payload FROM field_trials WHERE project=? ORDER BY rowid", (project,))]
        outcomes = ("correct", "unit_only", "wrong_rack", "wrong_unit", "abstained")

        def summarise(subset):
            counts = {o: sum(1 for t in subset if t["outcome"] == o) for o in outcomes}
            read = counts["correct"] + counts["unit_only"] + counts["wrong_rack"] + counts["wrong_unit"]
            times = sorted(t["ocr_ms"] for t in subset if t.get("ocr_ms") is not None)
            return {"photos": len(subset), "counts": counts,
                    "unit_correct": counts["correct"] + counts["unit_only"] + counts["wrong_rack"],
                    "dangerous": counts["wrong_unit"],
                    "unit_precision": round((read - counts["wrong_unit"]) / read, 4) if read else None,
                    "median_ms": times[len(times) // 2] if times else None}
        by_condition = {}
        for key in self.TRIAL_CONDITIONS:
            groups = {}
            for t in rows:
                groups.setdefault(t["conditions"].get(key, "not recorded"), []).append(t)
            by_condition[key] = {value: summarise(items) for value, items in sorted(groups.items())}
        return {"project": project, "overall": summarise(rows), "by_condition": by_condition,
                "codes": summarise([t for t in rows if t.get("code_read")]),
                "trials": rows[-200:],
                "note": "Truth is what the tester said the photo shows, entered before the reading appeared."}

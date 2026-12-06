"""Project-scoped immutable evidence, event identities and content-addressed snapshots."""
import base64
import copy
import hashlib
import json
import sqlite3
from pathlib import Path

from .import_csv import corroborate, read_project
from .tools import SCHEMA_VERSION, assess_staging, observe_delivery, explain_change, simulate_check


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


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
                ticks.append(int(value))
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
        if str(observation["time"]) != row.get("time"):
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
                writer.writerow([ref, kind, metadata.get("file", ""), digest, path])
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
                    pick_writer.writerow([hall, pick["unit_id"], pick["item_id"], pick["station"],
                                          " ".join(pick["evidence"])])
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

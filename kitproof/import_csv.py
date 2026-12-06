"""Import a complete, explicit CSV revision. A slip is evidence of a claim only."""
import csv
import datetime as _dt
import hashlib
import io
from pathlib import Path


COLUMNS = {
    "bom": {"hall", "revision", "item_id", "quantity", "unit", "effective_time"},
    "slip": {"unit_id", "item_id", "quantity", "effective_time"},
    "tally": {"unit_id", "item_id", "quantity", "state", "effective_time"},
    "schedule": {"hall", "priority", "effective_time"},
    "reservations": {"unit_id", "hall", "effective_time"},
    "observations": {"event_id", "unit_id", "station", "image_hash", "time", "evidence_quality"},
    "events": {"event_id", "type", "unit_id", "time", "hall"},
}


def integer(value, field, minimum=0):
    if isinstance(value, bool):
        raise ValueError(f"{field} must be an integer")
    try:
        result = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be an integer") from None
    if str(result) != str(value).strip() or result < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}")
    return result


def time_value(value, field="time"):
    """An order number (0, 1, 2...) or an ISO 8601 date-time, as one comparable integer.

    Date-times become seconds since 1970 (UTC; a time without a zone is read as UTC),
    so real timestamps from site systems order correctly. Source rows keep the text
    exactly as uploaded.
    """
    if isinstance(value, bool):
        raise ValueError(f"{field} must be an order number or an ISO date-time")
    if isinstance(value, int):
        if value < 0:
            raise ValueError(f"{field} must be >= 0")
        return value
    text = str(value).strip()
    if text.isdigit():
        return int(text)
    try:
        moment = _dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{field} must be an order number or an ISO date-time such as 2026-12-06T08:30") from None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=_dt.timezone.utc)
    seconds = int(moment.timestamp())
    if seconds < 0:
        raise ValueError(f"{field} must be after 1970")
    return seconds


def read_project(directory):
    directory = Path(directory).resolve()
    sources, tables, assets = {}, {}, {}
    for name, required in COLUMNS.items():
        path = directory / (name + ".csv")
        raw = path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        reader = csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline=""))
        if not required.issubset(reader.fieldnames or ()):
            raise ValueError(f"{path.name}: missing columns {sorted(required - set(reader.fieldnames or ()))!r}")
        rows = []
        for row_number, row in enumerate(reader, 2):
            if None in row or any(v is None for v in row.values()):
                raise ValueError(f"{path.name}:{row_number}: malformed CSV row")
            row = {key: value.strip() for key, value in row.items()}
            for key in required - {"unit_id", "hall"}:
                if not row[key]:
                    raise ValueError(f"{path.name}:{row_number}: {key} is required")
            ref = f"sha256:{digest}#row:{row_number}"
            sources[ref] = {"kind": "csv_row", "file": path.name, "file_hash": digest,
                            "row_number": row_number, "row": row, "file_bytes": raw}
            if row.get("asset"):
                asset = (directory / row["asset"]).resolve()
                if not asset.is_relative_to(directory) or not asset.is_file():
                    raise ValueError("Assets must be files inside the import directory")
                content = asset.read_bytes()
                asset_hash = hashlib.sha256(content).hexdigest()
                if name == "observations" and row["image_hash"] != asset_hash:
                    raise ValueError(f"{path.name}:{row_number}: image hash does not match the asset")
                asset_ref = f"asset:{asset_hash}"
                assets[asset_ref] = (asset.name, content)
                sources[ref]["asset_ref"] = asset_ref
            rows.append(dict(row, source=ref))
        tables[name] = rows

    styles = {"date-time" if not str(row[key]).strip().isdigit() else "order number"
              for name, rows in tables.items() for row in rows
              for key in ("time", "effective_time") if key in row and str(row[key]).strip()}
    if len(styles) > 1:
        raise ValueError("Use either order numbers or ISO date-times for every time column, not both")

    requirements, revisions = {}, {}
    for row in tables["bom"]:
        hall, item = row["hall"], row["item_id"]
        if not hall or row["unit"] != "kit":
            raise ValueError("BOM halls must be named; this demo supports indivisible 'kit' units")
        time_value(row["effective_time"], "effective_time")
        if hall in revisions and revisions[hall] != row["revision"]:
            raise ValueError("Import exactly one active BOM revision per hall")
        revisions[hall] = row["revision"]
        lines = requirements.setdefault(hall, {})
        if item in lines:
            raise ValueError(f"Duplicate BOM line {hall}/{item}")
        lines[item] = integer(row["quantity"], "quantity", 1)
    if not requirements:
        raise ValueError("At least one complete BOM is required")

    ranks, schedule_halls = {}, set()
    for row in tables["schedule"]:
        if row["hall"] not in requirements or row["hall"] in schedule_halls:
            raise ValueError("Schedule must have exactly one row per known hall")
        schedule_halls.add(row["hall"])
        rank = integer(row["priority"], "priority", 1)
        ranks.setdefault(rank, []).append(row["hall"])
        time_value(row["effective_time"], "effective_time")
    if schedule_halls != set(requirements):
        raise ValueError("Schedule must cover every hall")
    # Equal ranks form a group; allocation must not invent a preference within it.
    priority_groups = [sorted(ranks[rank]) for rank in sorted(ranks)]

    for row in tables["tally"]:
        if not row["unit_id"] or row["state"] not in {"accepted", "quarantined", "unknown"}:
            raise ValueError("Tally needs a physical ID and accepted/quarantined/unknown state")
        integer(row["quantity"], "tally quantity", 1)
        time_value(row["effective_time"], "effective_time")
    for row in tables["slip"]:
        integer(row["quantity"], "slip quantity", 1)
        time_value(row["effective_time"], "effective_time")
    reservations = []
    for row in tables["reservations"]:
        if not row["unit_id"] or row["hall"] not in requirements:
            raise ValueError("Reservation needs a physical ID and a known hall")
        time_value(row["effective_time"], "effective_time")
        reservations.append({key: row[key] for key in ("unit_id", "hall", "source")})
    observations = []
    for row in tables["observations"]:
        observations.append({"event_id": row["event_id"], "unit_id": row["unit_id"] or None,
                             "station": row["station"], "image_hash": row["image_hash"],
                             "time": time_value(row["time"], "time"),
                             "evidence_quality": row["evidence_quality"], "source": row["source"]})
    events = []
    for row in tables["events"]:
        events.append({"event_id": row["event_id"], "type": row["type"], "unit_id": row["unit_id"],
                       "time": time_value(row["time"], "time"), "hall": row["hall"] or None,
                       "source": row["source"]})
    payload = {"requirements": requirements, "priority": [], "priority_groups": priority_groups,
               "reservations": reservations, "observations": observations, "events": events,
               "tally": tables["tally"], "slip": tables["slip"], "revisions": revisions,
               "record_sources": sorted(row["source"] for name in ("bom", "schedule")
                                        for row in tables[name])}
    return corroborate(payload), sources, assets


def corroborate(payload):
    """Derive acceptance from the current tally, never from a photo caller's flag."""
    import copy
    result = copy.deepcopy(payload)
    tally = {}
    for row in result.get("tally", []):
        tally.setdefault(row["unit_id"], []).append(row)
    for obs in result.get("observations", []):
        rows = tally.get(obs.get("unit_id"), [])
        latest = max((time_value(r["effective_time"], "effective_time") for r in rows), default=-1)
        rows = [r for r in rows if time_value(r["effective_time"], "effective_time") == latest]
        valid = (bool(rows) and all(r["state"] == "accepted" and int(r["quantity"]) == 1 for r in rows)
                 and len({r["item_id"] for r in rows}) == 1)
        obs["contents_accepted"] = valid
        obs["item_id"] = rows[0]["item_id"] if rows else "__unknown__"
        obs["acceptance_sources"] = sorted({r["source"] for r in rows})
    return result

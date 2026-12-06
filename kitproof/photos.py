"""Metadata-free photo evidence, conservative Tesseract readings and saved replay.

This boundary reads labels. Tally acceptance and every staging decision still
come from Store. OCR scores are thresholds, never calibrated probabilities.
"""
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import time
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError

from .store import ProjectError, Store, canonical

MAX_BYTES = 12 * 1024 * 1024
MAX_PIXELS = 24_000_000
MIN_SCORE = 85
UNIT = re.compile(r"J[0-9]{2,6}\Z")
STATION = re.compile(r"[GR][0-9]{1,4}\Z")


def prepare_image(content, crop=None):
    """Return an oriented metadata-free original and crop, with pixel coordinates."""
    if not content or len(content) > MAX_BYTES:
        raise ProjectError("invalid_image", "Choose a JPEG, PNG or WebP image under 12 MB")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(content)) as source:
                if source.format not in {"JPEG", "PNG", "WEBP"} or getattr(source, "n_frames", 1) != 1:
                    raise ProjectError("invalid_image", "Choose a single JPEG, PNG or WebP image")
                if source.width * source.height > MAX_PIXELS:
                    raise ProjectError("invalid_image", "Resize the image to at most 24 megapixels")
                source = ImageOps.exif_transpose(source)
                # Copy pixels onto a new image: no EXIF, GPS, XMP or PNG text survives.
                clean = Image.new("RGB", source.size, "white")
                if source.mode == "RGBA":
                    clean.paste(source, mask=source.getchannel("A"))
                else:
                    clean.paste(source.convert("RGB"))
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError,
            Image.DecompressionBombWarning) as exc:
        raise ProjectError("invalid_image", "This image cannot be read safely; export it as JPEG or PNG") from exc
    box = [0, 0, clean.width, clean.height] if crop is None else crop
    if (not isinstance(box, list) or len(box) != 4 or any(type(n) is not int for n in box)
            or not (0 <= box[0] < box[2] <= clean.width and 0 <= box[1] < box[3] <= clean.height)):
        raise ProjectError("invalid_crop", "Crop coordinates must lie inside the oriented image")
    if box[2] - box[0] < 32 or box[3] - box[1] < 32:
        raise ProjectError("invalid_crop", "Choose a crop at least 32 pixels wide and tall")

    def png(image):
        output = io.BytesIO()
        image.save(output, format="PNG")
        return output.getvalue()

    return png(clean), png(clean.crop(tuple(box))), box, list(clean.size)


def registered_installations():
    """Find existing Windows installs without changing registry or PATH."""
    if os.name != "nt":
        return []
    import winreg
    paths = []
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\Tesseract-OCR", 0, winreg.KEY_READ | view) as key:
                    try:
                        location = winreg.QueryValueEx(key, "Path")[0]
                    except OSError:
                        location = ""
                    paths.append(location)
            except OSError:
                pass
    return list(dict.fromkeys(paths))


def tesseract_command():
    configured = os.environ.get("TESSERACT_CMD")
    if configured:
        return configured
    found = shutil.which("tesseract")
    if found:
        return found
    for location in (Path(__file__).resolve().parent.parent / ".tools/tesseract/tesseract.exe",
                     Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Tesseract-OCR/tesseract.exe",
                     *(Path(p) / "tesseract.exe" for p in registered_installations() if p)):
        if location.is_file():
            return str(location.resolve())
    return None


def tessdata_path():
    """English model for the in-process reader: TESSDATA_PREFIX, then a bundled copy."""
    for location in (os.environ.get("TESSDATA_PREFIX"), Path(__file__).resolve().parent / "tessdata",
                     "/usr/share/tesseract-ocr/5/tessdata", "/usr/share/tessdata"):
        if location and (Path(location) / "eng.traineddata").is_file():
            return str(location)
    return None


def library_reader():
    """The same Tesseract 5 engine linked in-process (tesserocr), for hosts without the CLI."""
    try:
        import tesserocr  # optional; installed for serverless hosting
    except ImportError:
        return None
    return tesserocr if tessdata_path() else None


def read_words_library(tesserocr, content):
    """Sparse-text words, scores and boxes from libtesseract; mirrors the CLI's --psm 11 tsv."""
    started_version = tesserocr.tesseract_version().splitlines()[0]
    try:
        with Image.open(io.BytesIO(content)) as image, \
                tesserocr.PyTessBaseAPI(path=tessdata_path(), lang="eng",
                                        psm=tesserocr.PSM.SPARSE_TEXT) as api:
            api.SetImage(image.convert("RGB"))
            api.Recognize()
            words = []
            iterator = api.GetIterator()
            level = tesserocr.RIL.WORD
            if iterator is not None:
                for word in tesserocr.iterate_level(iterator, level):
                    text = (word.GetUTF8Text(level) or "").strip()
                    box = word.BoundingBox(level)
                    if text and box:
                        left, top, right, bottom = box
                        words.append({"text": text, "score": float(word.Confidence(level)),
                                      "box": [left, top, right - left, bottom - top]})
        return words, {"engine": started_version, "language": "eng", "page_segmentation": 11,
                       "binding": "tesserocr"}
    except (RuntimeError, OSError, ValueError) as exc:
        return [], {"engine": "failed", "reason": f"OCR did not finish ({type(exc).__name__}); take a clearer photo"}


def reader_available():
    return bool(tesseract_command() or library_reader())


def read_words(content):
    """Run local OCR, returning exact words, scores and crop-relative rectangles."""
    command = tesseract_command()
    if not command:
        library = library_reader()
        if library:
            return read_words_library(library, content)
        return [], {"engine": "unavailable", "reason": "Install Tesseract 5 or set TESSERACT_CMD"}
    try:
        version = subprocess.run([command, "--version"], capture_output=True, text=True,
                                 timeout=5, check=True).stdout.splitlines()[0]
        with tempfile.TemporaryDirectory(prefix="kitproof-ocr-") as folder:
            path = Path(folder) / "crop.png"
            path.write_bytes(content)
            result = subprocess.run([command, str(path), "stdout", "-l", "eng", "--psm", "11", "tsv"],
                                    capture_output=True, text=True, encoding="utf-8", errors="replace",
                                    timeout=20, check=True)
        words = []
        for row in csv.DictReader(io.StringIO(result.stdout), delimiter="\t"):
            if row["level"] == "5" and row["text"].strip():
                words.append({"text": row["text"].strip(), "score": float(row["conf"]),
                              "box": [int(row[k]) for k in ("left", "top", "width", "height")]})
        return words, {"engine": version, "language": "eng", "page_segmentation": 11}
    except (OSError, subprocess.SubprocessError, ValueError, KeyError) as exc:
        return [], {"engine": "failed", "reason": f"OCR did not finish ({type(exc).__name__}); take a clearer photo"}


def classify(words, checked_station=None):
    """No fuzzy label matching, forced tally match, digit repair or guessed ID."""
    if checked_station is not None and (not isinstance(checked_station, str) or not STATION.fullmatch(checked_station)):
        raise ProjectError("invalid_station", "Use the rack card you checked, such as R2 or G1")
    units, stations = set(), set()
    for word in words:
        text = word["text"].upper().strip(".,:;()[]")
        if word["score"] >= MIN_SCORE:
            if UNIT.fullmatch(text):
                units.add(text)
            if STATION.fullmatch(text):
                stations.add(text)
    station = next(iter(stations)) if len(stations) == 1 else None
    if len(stations) > 1 or (checked_station and station and checked_station != station):
        station = None
        station_issue = "Conflicting rack cards; photograph one carton and its current rack together"
    else:
        station = station or checked_station
        station_issue = None if station else "Include a readable rack card, or enter the rack you physically checked"
    quality = "legible" if len(units) == 1 and station else ("ambiguous" if len(units) > 1 else "unreadable")
    return {"unit_id": next(iter(units)) if quality == "legible" else None,
            "station": station, "evidence_quality": quality, "unit_candidates": sorted(units),
            "station_candidates": sorted(stations), "station_issue": station_issue,
            "station_origin": "ocr" if station in stations else ("operator_checked" if station else None),
            "check": None if quality == "legible" else "Take a closer photo with one complete carton label and its rack card"}


class PhotoFlow:
    def __init__(self, store):
        self.store = store
        self.store.db.execute("""CREATE TABLE IF NOT EXISTS photo_captures (
            project TEXT NOT NULL, capture_id TEXT NOT NULL, payload TEXT NOT NULL,
            PRIMARY KEY(project, capture_id))""")
        self.store.db.commit()
        self.store.db.execute("""CREATE TABLE IF NOT EXISTS photo_applications (
            project TEXT NOT NULL, capture_id TEXT NOT NULL, snapshot TEXT NOT NULL,
            PRIMARY KEY(project, capture_id, snapshot))""")
        self.store.db.commit()

    def capture(self, project, snapshot, content, *, crop=None, checked_station=None,
                tick=None, input_kind="uploaded_image"):
        assessment = self.store.assess(project, snapshot)
        if tick is None:
            tick = assessment["as_of_time"] + 1
        if type(tick) is not int or tick < 0:
            raise ProjectError("invalid_time", "Capture time must be a nonnegative integer project tick")
        if not isinstance(input_kind, str) or input_kind not in {"uploaded_image", "synthetic_test_image"}:
            raise ProjectError("invalid_input_kind", "Use uploaded_image or synthetic_test_image")
        # Committed development cards can never be presented as genuine uploads.
        digest = hashlib.sha256(content).hexdigest()
        fixtures = Path(__file__).resolve().parent.parent / "fixtures/photos"
        if any(hashlib.sha256(p.read_bytes()).hexdigest() == digest for p in fixtures.glob("*.png")):
            input_kind = "synthetic_test_image"
        original, cropped, box, dimensions = prepare_image(content, crop)
        started = time.perf_counter()
        words, engine = read_words(cropped)
        elapsed = round((time.perf_counter() - started) * 1000, 2)
        if "SYNTHETIC TEST IMAGE" in " ".join(w["text"].upper() for w in words):
            input_kind = "synthetic_test_image"
        decision = classify(words, checked_station)
        provenance = {"input_sha256": hashlib.sha256(content).hexdigest(),
                      "photo_ref": self.store.register_asset(project, "photo.png", original),
                      "crop_box": box, "photo_dimensions": dimensions, "input_kind": input_kind,
                      "reading_method": "local_ocr", "ocr": engine, "words": words,
                      "minimum_word_score": MIN_SCORE, "station_origin": decision["station_origin"],
                      "checked_station": checked_station, "cost_usd": 0}
        identity = dict(provenance, crop_sha256=hashlib.sha256(cropped).hexdigest(), tick=tick,
                        unit_id=decision["unit_id"], station=decision["station"])
        capture_id = "capture-" + hashlib.sha256(canonical(identity).encode()).hexdigest()
        reading = None
        if decision["station"]:
            reading = {"event_id": capture_id, "unit_id": decision["unit_id"],
                       "station": decision["station"], "image_hash": identity["crop_sha256"],
                       "time": tick, "evidence_quality": decision["evidence_quality"]}
            with tempfile.TemporaryDirectory(prefix="kitproof-register-") as folder:
                path = Path(folder) / "crop.png"
                path.write_bytes(cropped)
                reading = self.store.register_observation(project, reading, path, provenance=provenance)
        result = {"capture_id": capture_id, "project": project, "base_snapshot": snapshot,
                  "reading": reading, "classification": decision, "provenance": provenance,
                  "crop_ref": self.store.register_asset(project, "crop.png", cropped),
                  "ocr_elapsed_ms": elapsed, "mode": "fresh_ocr", "applied": False}
        with self.store.db:
            self.store.db.execute("INSERT OR IGNORE INTO photo_captures VALUES (?, ?, ?)",
                                  (project, capture_id, canonical(result)))
        return self.get(project, capture_id)

    def get(self, project, capture_id):
        row = self.store.db.execute("SELECT payload FROM photo_captures WHERE project=? AND capture_id=?",
                                    (project, capture_id)).fetchone()
        if row is None:
            raise ProjectError("missing_capture", "Capture not found in this project")
        return json.loads(row[0])

    def apply(self, project, snapshot, capture_id, *, replay=False):
        capture = self.get(project, capture_id)
        if not capture["reading"]:
            raise ProjectError("missing_station", capture["classification"]["station_issue"])
        used = self.store.db.execute("SELECT 1 FROM photo_applications WHERE project=? AND capture_id=?",
                                     (project, capture_id)).fetchone()
        result = self.store.observe(project, snapshot, capture["reading"])
        with self.store.db:
            self.store.db.execute("INSERT OR IGNORE INTO photo_applications VALUES (?, ?, ?)",
                                  (project, capture_id, result["snapshot"]))
        return {"capture": capture, "snapshot": result["snapshot"],
                "assessment": self.store.assess(project, result["snapshot"]),
                "change": self.store.compare(project, snapshot, result["snapshot"]),
                "mode": "cached_replay" if replay or used else "fresh_ocr",
                "input_kind": capture["provenance"]["input_kind"]}

    def list(self, project):
        rows = self.store.db.execute("SELECT payload FROM photo_captures WHERE project=? ORDER BY rowid DESC LIMIT 100",
                                     (project,)).fetchall()
        return [json.loads(row[0]) for row in rows]


def main(argv=None):
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".kitproof/kitproof.sqlite3")
    parser.add_argument("project")
    parser.add_argument("snapshot")
    parser.add_argument("image")
    parser.add_argument("--station", help="Only a rack card physically checked by the operator")
    parser.add_argument("--time", type=int)
    parser.add_argument("--synthetic-test", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args(argv)
    with Store(args.db) as store:
        flow = PhotoFlow(store)
        result = flow.capture(args.project, args.snapshot, Path(args.image).read_bytes(),
                              checked_station=args.station, tick=args.time,
                              input_kind="synthetic_test_image" if args.synthetic_test else "uploaded_image")
        if args.apply:
            result = flow.apply(args.project, args.snapshot, result["capture_id"])
        print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

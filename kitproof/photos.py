"""Metadata-free photo evidence, conservative Tesseract readings and saved replay.

This boundary reads labels. Tally acceptance and every staging decision still
come from Store. OCR scores are thresholds, never calibrated probabilities.
"""
import concurrent.futures
import csv
import hashlib
import io
import json
import math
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
                photo_source = source.format == "JPEG"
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

    def encode(image):
        # Camera photos are archived as metadata-free JPEG (pixels re-encoded, no EXIF/GPS);
        # small or lossless sources stay PNG. A 12 MP PNG would take seconds and ~20 MB.
        output = io.BytesIO()
        if photo_source or image.width * image.height > 2_000_000:
            image.save(output, format="JPEG", quality=90, optimize=True)
        else:
            image.save(output, format="PNG")
        return output.getvalue()

    return encode(clean), encode(clean.crop(tuple(box))), box, list(clean.size)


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


def read_words_single(content):
    """One sparse-text Tesseract pass (the original reader), kept for comparison and parity."""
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


OCR_MAX_SIDE = 2200


def ocr_sized(content):
    """Phone photos are often 12 MP; shrink very large crops so three OCR passes stay quick.

    The archived crop keeps full resolution; only the copy sent to the reader is smaller.
    """
    with Image.open(io.BytesIO(content)) as image:
        longest = max(image.size)
        if longest <= OCR_MAX_SIDE:
            return content
        ratio = OCR_MAX_SIDE / longest
        smaller = image.resize((max(1, int(image.width * ratio)), max(1, int(image.height * ratio))), Image.LANCZOS)
        output = io.BytesIO()
        smaller.save(output, format="PNG", compress_level=1)  # temporary reader copy: speed over size
        return output.getvalue()


def _prepared(content, height=96, big_side=1200):
    """A second view for the reader: enlarge small crops, shrink large photos, stretch contrast.

    Small crops gain legible strokes when enlarged; large phone frames read big or
    slightly blurred print better when reduced. Returns the image and its scale.
    """
    with Image.open(io.BytesIO(content)) as image:
        grey = ImageOps.autocontrast(image.convert("L"), cutoff=1)
        scale = 1.0
        if grey.height < height:
            scale = float(max(1, height // max(1, grey.height)))
        elif max(grey.size) > big_side * 1.4:
            scale = big_side / max(grey.size)
        if scale != 1.0:
            grey = grey.resize((max(1, int(grey.width * scale)), max(1, int(grey.height * scale))), Image.LANCZOS)
        background = 255 if grey.getpixel((0, 0)) > 127 else 0
        grey = ImageOps.expand(grey, border=20, fill=background)
        output = io.BytesIO()
        grey.save(output, format="PNG", compress_level=1)
        return output.getvalue(), scale


def _tesseract(content, psm):
    command = tesseract_command()
    with tempfile.TemporaryDirectory(prefix="kitproof-ocr-") as folder:
        path = Path(folder) / "crop.png"
        path.write_bytes(content)
        result = subprocess.run([command, str(path), "stdout", "-l", "eng", "--psm", str(psm), "tsv"],
                                capture_output=True, text=True, encoding="utf-8", errors="replace",
                                timeout=20, check=True)
    return [{"text": row["text"].strip(), "score": float(row["conf"]),
             "box": [int(row[k]) for k in ("left", "top", "width", "height")]}
            for row in csv.DictReader(io.StringIO(result.stdout), delimiter="\t")
            if row["level"] == "5" and row["text"].strip()]


def read_codes(content):
    """Decode QR codes and 1D barcodes exactly (OpenCV, optional). A decoded code is not a guess."""
    try:
        import cv2
        import numpy
    except ImportError:
        return [], None
    try:
        image = cv2.imdecode(numpy.frombuffer(content, numpy.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return [], "opencv"
        found = []

        def box(points):
            if points is None:
                return [0, 0, 0, 0]
            pts = numpy.asarray(points).reshape(-1, 2)
            x0, y0 = pts.min(axis=0)
            x1, y1 = pts.max(axis=0)
            return [int(x0), int(y0), int(x1 - x0), int(y1 - y0)]
        ok, texts, points, _ = cv2.QRCodeDetector().detectAndDecodeMulti(image)
        if ok:
            for index, text in enumerate(texts):
                if text:
                    found.append({"text": text.strip(), "score": 100.0, "kind": "qr",
                                  "box": box(points[index] if points is not None else None)})
        if hasattr(cv2, "barcode"):
            result = cv2.barcode.BarcodeDetector().detectAndDecodeWithType(image)
            ok = result[0] if isinstance(result[0], bool) else bool(result[0])
            texts = result[1] if isinstance(result[0], bool) else result[0]
            points = result[3] if isinstance(result[0], bool) and len(result) > 3 else None
            for index, text in enumerate(texts or ()):
                if text:
                    found.append({"text": text.strip(), "score": 100.0, "kind": "barcode",
                                  "box": box(points[index] if points is not None else None)})
        return found, "opencv " + cv2.__version__
    except Exception:  # a code reader failure must never block the label reading
        return [], "opencv"


CONSENSUS = 2  # of the three passes below


def read_words(content):
    """Read a crop with three OCR passes and keep only words at least two passes agree on.

    Measured on 150 real photographed number crops (TextOCR, see real_photo_eval):
    one sparse pass read 11 exactly and 5 confidently wrong; two-of-three consensus
    reads 17 exactly and 2 confidently wrong, at the same 85 threshold. Words without
    agreement stay in the provenance but are capped below the threshold, so they can
    never identify a unit. Decoded QR codes and barcodes are exact and always kept.
    """
    words, engine = read_words_single(content)
    if engine.get("engine") in ("unavailable", "failed"):
        codes, _ = read_codes(content)
        return codes, engine
    passes = [("original, sparse text", words, 1)]
    if tesseract_command():
        try:
            prepared, scale = _prepared(content)
            label = "enlarged" if scale > 1 else "reduced" if scale < 1 else "contrast-stretched"
            with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                sparse = pool.submit(_tesseract, prepared, 11)
                block = pool.submit(_tesseract, prepared, 6)
                passes.append((f"{label}, sparse text", sparse.result(), scale))
                passes.append((f"{label}, uniform block", block.result(), scale))
        except (OSError, subprocess.SubprocessError, ValueError, KeyError):
            pass
    votes, best = {}, {}
    for name, found, scale in passes:
        seen = set()
        for word in found:
            key = word["text"].upper().strip(".,:;()[]{}'\"!|")
            if not key:
                continue
            if name != passes[0][0]:
                left, top, width, height = word["box"]
                word = dict(word, box=[int((left - 20) / scale), int((top - 20) / scale),
                                       int(width / scale), int(height / scale)])
            if word["score"] >= MIN_SCORE and key not in seen:
                votes[key] = votes.get(key, 0) + 1
                seen.add(key)
            if key not in best or word["score"] > best[key]["score"]:
                best[key] = dict(word, passes=[])
            best[key]["passes"].append(name)
    required = CONSENSUS if len(passes) >= 3 else 1
    merged = []
    for key, word in best.items():
        agreed = votes.get(key, 0) >= required
        merged.append(dict(word, agreed=agreed, votes=votes.get(key, 0),
                           score=word["score"] if agreed else min(word["score"], MIN_SCORE - 1)))
    codes, code_engine = read_codes(content)
    engine = dict(engine, passes=[name for name, _, _ in passes], consensus=f"{required} of {len(passes)}",
                  code_reader=code_engine)
    return merged + codes, engine


UNIT_MASK_DEFAULT = "J##+"
STATION_MASK_DEFAULT = "G#+, R#+"


def mask_pattern(masks):
    """Turn simple label masks into a safe regex. # digit, A letter, ? letter or digit,
    + after a symbol repeats it; everything else is literal. Example: "PKG-####, J##+"."""
    if not isinstance(masks, str) or len(masks) > 200:
        raise ProjectError("invalid_mask", "Use up to 200 characters of label masks")
    parts = []
    for mask in (m.strip().upper() for m in masks.split(",")):
        if not mask:
            continue
        if len(mask) > 40:
            raise ProjectError("invalid_mask", "Each label mask can be at most 40 characters")
        out, previous = [], None
        for char in mask:
            if char == "+":
                if previous is None or out[-1].endswith("+"):
                    raise ProjectError("invalid_mask", "Put + right after #, A or ?")
                out[-1] += "+"
                continue
            token = {"#": "[0-9]", "A": "[A-Z]", "?": "[A-Z0-9]"}.get(char, re.escape(char))
            out.append(token)
            previous = char
        parts.append("".join(out))
    if not parts:
        raise ProjectError("invalid_mask", "Give at least one label mask")
    return re.compile("(?:" + "|".join(parts) + r")\Z")


def _token(text):
    return text.upper().strip(".,:;()[]{}'\"!|")


def classify(words, checked_station=None, *, known_units=None, known_stations=None,
             unit_masks=None, station_masks=None):
    """Exact label rules: a unit is a project unit ID or matches the project's mask; no fuzzy match.

    known_units come from the project's own tally, delivery note and sightings, so
    a site's own label format works without configuration. Separators are ignored
    only when that maps to exactly one known unit.
    """
    unit_rule = mask_pattern(unit_masks) if unit_masks else UNIT
    station_rule = mask_pattern(station_masks) if station_masks else STATION
    known_units = {u.upper(): u for u in (known_units or ()) if isinstance(u, str) and u}
    loose = {}
    for upper, original in known_units.items():
        loose.setdefault(re.sub(r"[^A-Z0-9]", "", upper), set()).add(original)
    known_stations = {s.upper() for s in (known_stations or ()) if isinstance(s, str) and s}
    if checked_station is not None and isinstance(checked_station, str):
        checked_station = checked_station.strip().upper()
        if not (station_rule.fullmatch(checked_station) or checked_station in known_stations
                or STATION.fullmatch(checked_station)):
            raise ProjectError("invalid_station", "Use the rack card you checked, such as R2 or G1")
    remapped = []
    for word in words:
        text = _token(word["text"])
        if text in known_units:
            text = known_units[text]
        elif len(loose.get(re.sub(r"[^A-Z0-9]", "", text), ())) == 1 and word["score"] >= MIN_SCORE:
            text = next(iter(loose[re.sub(r"[^A-Z0-9]", "", text)]))
        remapped.append(dict(word, text=text))
    return _classify_rules(remapped, checked_station, unit_rule, station_rule,
                           set(known_units.values()), known_stations)


def _classify_rules(words, checked_station, unit_rule, station_rule, known_units, known_stations):
    """No fuzzy label matching, forced tally match, digit repair or guessed ID."""
    if checked_station is not None and not isinstance(checked_station, str):
        raise ProjectError("invalid_station", "Use the rack card you checked, such as R2 or G1")
    units, stations = set(), set()
    for word in words:
        raw = word["text"].strip(".,:;()[]{}'\"!|")
        text = raw.upper()
        if word["score"] >= MIN_SCORE:
            is_known = raw in known_units
            is_unit = is_known or bool(unit_rule.fullmatch(text))
            is_station = bool(station_rule.fullmatch(text)) or text in known_stations
            if is_unit and (is_known or not is_station):
                units.add(raw if is_known else text)
            elif is_station:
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
                tick=None, input_kind="uploaded_image", reviewed_scene=None):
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
        if any(hashlib.sha256(p.read_bytes()).hexdigest() == digest for pattern in ("*.png", "*.jpg") for p in fixtures.rglob(pattern)):
            input_kind = "synthetic_test_image"
        original, cropped, box, dimensions = prepare_image(content, crop)
        started = time.perf_counter()
        reader_input = ocr_sized(cropped)
        if reviewed_scene is None:
            words, engine = read_words(reader_input)
        else:
            # An explicit demonstration replay, never an OCR success. Only these
            # exact generated files can use the visible, manually reviewed labels.
            labels = {"j17-g1": ("J17", "G1"), "j17-r1": ("J17", "R1"),
                      "j18-r2": ("J18", "R2"), "unreadable-r2": (None, "R2")}
            sample = fixtures / "generated" / (str(reviewed_scene) + ".jpg")
            if (project != "two-halls" or reviewed_scene not in labels or crop is not None
                    or hashlib.sha256(sample.read_bytes()).hexdigest() != digest):
                raise ProjectError("invalid_demo", "Reviewed demo readings apply only to the exact sample scenes")
            words = [{"text": text, "score": 100, "box": [0, 0, 0, 0],
                      "basis": "manually reviewed generated demo label; not an OCR confidence"}
                     for text in labels[reviewed_scene] if text]
            engine = {"engine": "reviewed demo reading", "binding": "manual_demo",
                      "reason": "Saved label transcription for guided replay; no OCR was performed"}
            input_kind = "synthetic_test_image"
        if reader_input is not cropped:
            engine = dict(engine, reader_input=f"crop shrunk to {OCR_MAX_SIDE} px on its longest side; word boxes use that size")
        elapsed = round((time.perf_counter() - started) * 1000, 2)
        if "SYNTHETIC TEST IMAGE" in " ".join(w["text"].upper() for w in words):
            input_kind = "synthetic_test_image"
        context = self.store.label_context(project, snapshot)
        decision = classify(words, checked_station, known_units=context["known_units"],
                            known_stations=context["known_stations"],
                            unit_masks=context["unit_masks"] or None, station_masks=context["station_masks"] or None)
        provenance = {"input_sha256": hashlib.sha256(content).hexdigest(),
                      "photo_ref": self.store.register_asset(project, "photo.png", original),
                      "crop_box": box, "photo_dimensions": dimensions, "input_kind": input_kind,
                      "reading_method": "reviewed_demo" if reviewed_scene else "local_ocr", "ocr": engine, "words": words,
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
                  "ocr_elapsed_ms": None if reviewed_scene else elapsed,
                  "mode": "reviewed_demo" if reviewed_scene else "fresh_ocr", "applied": False}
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
                "mode": "cached_replay" if replay or used else capture["mode"],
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

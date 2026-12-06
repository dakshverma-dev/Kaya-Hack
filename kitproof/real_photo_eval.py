"""Measure the label reader on real photographed text from Hugging Face datasets.

KitProof's sample cards are synthetic. This benchmark asks the question a site
would ask first: on real camera photos of printed numbers, how often does the
reader return the right text, abstain, or confidently return the WRONG text?
A confident wrong read is the dangerous outcome; an abstention only costs a check.

Data (evaluation only, never committed or redistributed):
  MiXaiLL76/TextOCR_OCR, split test_numbers  (word crops from TextOCR / Open Images photos)
  MiXaiLL76/ICDAR2015_OCR, split test_numbers (ICDAR 2015 incidental scene text crops)
Both are listed on the Hub with an MIT tag; the underlying datasets carry their own terms.

Usage:
  python -m kitproof.real_photo_eval download [--dir .kitproof/hf]
  python -m kitproof.real_photo_eval run [--dir .kitproof/hf] [--limit N] [--out results.json]
Requires pyarrow (pip install pyarrow); the web app itself does not.
"""
import argparse
import io
import json
import re
import statistics
import time
import urllib.request
from pathlib import Path

from PIL import Image

from . import photos

SOURCES = {
    "textocr_test_numbers": ("MiXaiLL76/TextOCR_OCR",
                             "https://huggingface.co/datasets/MiXaiLL76/TextOCR_OCR/resolve/refs%2Fconvert%2Fparquet/default/test_numbers/0000.parquet"),
    "icdar2015_test_numbers": ("MiXaiLL76/ICDAR2015_OCR",
                               "https://huggingface.co/datasets/MiXaiLL76/ICDAR2015_OCR/resolve/refs%2Fconvert%2Fparquet/default/test_numbers/0000.parquet"),
}


def normalise(text):
    return re.sub(r"[^A-Z0-9]", "", str(text).upper())


def download(folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    for name, (_, url) in SOURCES.items():
        path = folder / f"{name}.parquet"
        if not path.exists():
            with urllib.request.urlopen(url, timeout=300) as response:
                path.write_bytes(response.read())
        print(name, path.stat().st_size, "bytes")


def load(folder, limit=None):
    import pyarrow.parquet as pq
    rows = []
    for name in SOURCES:
        path = Path(folder) / f"{name}.parquet"
        table = pq.read_table(path).to_pylist()
        for index, row in enumerate(table):
            image = row["image"]
            data = image.get("bytes") if isinstance(image, dict) else image
            if data and normalise(row["text"]):
                rows.append({"source": name, "index": index, "truth": normalise(row["text"]), "image": data})
    return rows[:limit] if limit else rows


def outcome(words, truth):
    accepted = {normalise(w["text"]) for w in words if w["score"] >= photos.MIN_SCORE and normalise(w["text"])}
    if not accepted:
        return "no_read"
    if len(accepted) > 1:
        return "ambiguous"
    return "exact" if truth in accepted else "confident_wrong"


def run(folder, limit=None):
    rows = load(folder, limit)
    readers = {"single_pass (before)": photos.read_words_single, "multi_pass (now)": photos.read_words}
    report = {"date": time.strftime("%Y-%m-%d"), "threshold": photos.MIN_SCORE,
              "datasets": {k: v[0] for k, v in SOURCES.items()}, "samples": len(rows), "readers": {}}
    for label, reader in readers.items():
        counts = {"exact": 0, "confident_wrong": 0, "ambiguous": 0, "no_read": 0}
        timings, wrong = [], []
        for row in rows:
            with Image.open(io.BytesIO(row["image"])) as img:
                buffer = io.BytesIO()
                img.convert("RGB").save(buffer, format="PNG")
            started = time.perf_counter()
            words, _ = reader(buffer.getvalue())
            timings.append((time.perf_counter() - started) * 1000)
            result = outcome(words, row["truth"])
            counts[result] += 1
            if result == "confident_wrong" and len(wrong) < 12:
                wrong.append({"source": row["source"], "index": row["index"], "truth": row["truth"],
                              "read": sorted({normalise(w["text"]) for w in words if w["score"] >= photos.MIN_SCORE})})
        n = len(rows)
        report["readers"][label] = {
            "counts": counts,
            "rates": {k: round(v / n, 4) for k, v in counts.items()},
            "precision_when_reading": round(counts["exact"] / max(1, counts["exact"] + counts["confident_wrong"]), 4),
            "latency_ms": {"mean": round(statistics.fmean(timings), 1),
                           "p95": round(sorted(timings)[int(0.95 * (n - 1))], 1)},
            "confident_wrong_examples": wrong}
    report["interpretation"] = ("Each crop is one real photographed word containing digits. 'exact' means the reader "
                                "returned only the true text; 'confident_wrong' means it returned different text above "
                                "the threshold (in KitProof such a token must still equal a known unit ID from the "
                                "project records to count); 'ambiguous' and 'no_read' abstain and ask for a check.")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["download", "run"])
    parser.add_argument("--dir", default=".kitproof/hf")
    parser.add_argument("--limit", type=int)
    parser.add_argument("--out")
    args = parser.parse_args(argv)
    if args.command == "download":
        download(args.dir)
        return 0
    report = run(args.dir, args.limit)
    text = json.dumps(report, indent=2)
    if args.out:
        Path(args.out).write_text(text + "\n")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

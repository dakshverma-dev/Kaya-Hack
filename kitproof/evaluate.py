"""Score KitProof and its baselines on a manifest of scenes.

Implements the measures in docs/EVALUATION.md (prompts-and-docs branch):

  exact decisions       the promised halls match the expected answer, and a
                        required human review was flagged
  false ready           halls promised that the evidence does not support,
                        over the halls that were truly not ready
  decisive coverage     resolvable scenes answered correctly without asking
                        for review, over all resolvable scenes
  sent to review        scenes that need review where the system flagged it
  evidence audit        promised units that lack a located finding with evidence
  next-check accuracy   the suggested next check names an acceptable unit or
                        station
  latency               per-scene time, first pass (cold) and second pass (warm)

Usage:
  python -m kitproof.evaluate run <manifest.json> [--systems kitproof,slip_count] [--out results.json]
  python -m kitproof.evaluate fingerprint <manifest.json>
  python -m kitproof.evaluate check <manifest.json>     (format check only; runs no system)

Two manifest formats are accepted.

1. "scenes" (practice set; paths are relative to the manifest file):

  {"name": "...", "level": "decision", "scenes": [
     {"id": "dev_01", "kind": "clean", "input": "scenes/dev_01.json",
      "expected": {"promised_halls": ["A"], "needs_human_review": false,
                   "acceptable_checks": [], "resolvable": true}}]}

   `resolvable` defaults to `not needs_human_review`.

2. "cases" (blind set; everything in one file):

  {"case_count": 24, "cases": [
     {"case_id": "...", "category": "clean", "title": "...",
      "snapshot": {<the scene, same fields as a practice scene file>},
      "inputs": {"packing_slip": {"lists_units": [...]}, ...},
      "expected": {"promised_halls": [...], "acceptable_alternative_promises": [[...]],
                   "human_review_required": false, "acceptable_next_checks": [...],
                   "must_not_be_ready": [...], ...}}]}

   Systems receive only the snapshot, plus the slip count taken from
   inputs.packing_slip.lists_units for the delivery-note baseline. They never
   see `expected`. An alternative promise counts as a correct decision. When
   `must_not_be_ready` is present it defines the false-ready halls and their
   denominator; otherwise every hall outside the expected answer does.

The blind set lives in data/blind/ and is never committed.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import hashlib
import json
import pathlib
import platform
import subprocess
import sys
import time

from .baselines import SYSTEMS


# --- Loading and fingerprinting --------------------------------------------------------------

def _case_to_scene(case):
    """Turn one "cases"-format entry into (scoring entry, system payload)."""
    exp = case.get("expected", {})
    entry = {
        "id": case["case_id"],
        "kind": case.get("category", ""),
        "expected": {
            "promised_halls": exp.get("promised_halls", []),
            "alternatives": exp.get("acceptable_alternative_promises", []),
            "needs_human_review": exp.get("human_review_required", False),
            "acceptable_checks": exp.get("acceptable_next_checks", []),
        },
    }
    if "must_not_be_ready" in exp:
        entry["expected"]["must_not_be_ready"] = exp["must_not_be_ready"]
    payload = dict(case["snapshot"])
    entry["hall_ids"] = sorted(payload.get("requirements", {}))
    slip = (case.get("inputs") or {}).get("packing_slip")
    if "slip" not in payload and isinstance(slip, dict) and "lists_units" in slip:
        payload["slip"] = {"count": len(slip["lists_units"]), "source": slip.get("source", "")}
    return entry, payload


def load_manifest(path):
    path = pathlib.Path(path)
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if "cases" in manifest:
        return manifest, [_case_to_scene(c) for c in manifest["cases"]]
    base = path.parent
    scenes = []
    for entry in manifest["scenes"]:
        scene_path = base / entry["input"]
        payload = json.loads(scene_path.read_text(encoding="utf-8"))
        scenes.append((dict(entry, hall_ids=sorted(payload.get("requirements", {}))), payload))
    return manifest, scenes


def set_name(manifest) -> str:
    return manifest.get("name") or manifest.get("manifest") or ""


def fingerprint(path) -> str:
    """One SHA-256 over the manifest and every scene file it references.

    Record this in the log when the set is frozen. Any later edit to the
    manifest or to a scene changes the fingerprint.
    """
    path = pathlib.Path(path)
    manifest = json.loads(path.read_text(encoding="utf-8"))

    def _bytes(p):
        # Windows and Linux checkouts can differ only in line endings; ignore that.
        return pathlib.Path(p).read_bytes().replace(b"\r\n", b"\n")

    digest = hashlib.sha256()
    digest.update(b"manifest\0" + _bytes(path))
    # A "cases" manifest embeds every scene, so the manifest alone is the whole set.
    for rel in sorted(entry["input"] for entry in manifest.get("scenes", [])):
        digest.update(b"\0scene\0" + rel.encode("utf-8") + b"\0")
        digest.update(_bytes(path.parent / rel))
    return digest.hexdigest()


# --- Scoring one result ----------------------------------------------------------------------

def _flagged_review(result) -> bool:
    return bool(result.get("human_review_required")) or bool(result.get("review_requests"))


def _check_ok(result, acceptable) -> bool:
    check = result.get("next_useful_check") or {}
    return bool(check) and (check.get("unit_id") in acceptable or check.get("station") in acceptable)


def _unsupported_units(result):
    """Promised units that have no located finding with at least one source."""
    located = {
        f["unit_id"]
        for f in result.get("findings", [])
        if f.get("status") == "located" and f.get("evidence")
    }
    missing = []
    for hall, units in result.get("proposal", {}).get("assignments", {}).items():
        for unit in units:
            if unit not in located:
                missing.append(f"{hall}:{unit}")
    return missing


def score_scene(entry, result) -> dict:
    expected = entry["expected"]
    exp_halls = set(expected.get("promised_halls", []))
    accepted = [exp_halls] + [set(alt) for alt in expected.get("alternatives", [])]
    needs_review = bool(expected.get("needs_human_review", False))
    resolvable = bool(expected.get("resolvable", not needs_review))
    acceptable = expected.get("acceptable_checks", [])
    # The system under test cannot define its own denominator or invent halls.
    all_halls = set(entry.get("hall_ids", result.get("halls", {}))) or exp_halls

    got = set(result.get("proposal", {}).get("promised_halls", []))
    flagged = _flagged_review(result)
    halls_match = got in accepted

    if "must_not_be_ready" in expected:
        not_ready = set(expected["must_not_be_ready"])
        false_ready = got & not_ready
    else:
        not_ready = all_halls - exp_halls
        false_ready = set() if halls_match else got & not_ready

    return {
        "id": entry["id"],
        "kind": entry.get("kind", ""),
        "expected": sorted(exp_halls),
        "got": sorted(got),
        "exact": halls_match and (flagged or not needs_review) and not result.get("system_error"),
        "false_ready": sorted(false_ready),
        "invalid_promised_halls": sorted(got - all_halls),
        "truly_not_ready": sorted(not_ready),
        "needs_review": needs_review,
        "flagged_review": flagged,
        "resolvable": resolvable,
        "decisive_correct": resolvable and halls_match and not flagged and not result.get("system_error"),
        "system_error": result.get("system_error"),
        "check_scored": bool(acceptable),
        "check_ok": _check_ok(result, acceptable) if acceptable else None,
        "unsupported_units": _unsupported_units(result) if got else [],
    }


# --- Running a system over the whole set -----------------------------------------------------

def run_system(name, scenes):
    fn = SYSTEMS[name]
    passes = []
    for _ in range(2):  # legacy cold/warm keys mean first/second sequential pass
        timings, results = [], []
        for _entry, payload in scenes:
            start = time.perf_counter()
            results.append(fn(payload))
            timings.append((time.perf_counter() - start) * 1000.0)
        passes.append((timings, results))
    (cold_ms, results), (warm_ms, _) = passes
    rows = [score_scene(entry, res) for (entry, _), res in zip(scenes, results)]
    report = summarise(name, rows, cold_ms, warm_ms)
    report["run_metadata"] = [dict(r["model_run"], measurement_pass=i + 1)
                              for i, (_, outputs) in enumerate(passes)
                              for r in outputs if r.get("model_run")]
    report["timing_definition"] = "First and second sequential passes; model load time is recorded separately when available"
    return report


def _ratio(num, den):
    return {"num": num, "den": den}


def summarise(name, rows, cold_ms, warm_ms) -> dict:
    n = len(rows)
    resolvable = [r for r in rows if r["resolvable"]]
    review = [r for r in rows if r["needs_review"]]
    checks = [r for r in rows if r["check_scored"]]
    return {
        "system": name,
        "scenes": n,
        "exact": _ratio(sum(r["exact"] for r in rows), n),
        "false_ready": _ratio(
            sum(len(r["false_ready"]) for r in rows),
            sum(len(r["truly_not_ready"]) for r in rows),
        ),
        "decisive_coverage": _ratio(sum(r["decisive_correct"] for r in resolvable), len(resolvable)),
        "sent_to_review": _ratio(sum(r["flagged_review"] for r in review), len(review)),
        "next_check_ok": _ratio(sum(bool(r["check_ok"]) for r in checks), len(checks)),
        "unsupported_units": sum(len(r["unsupported_units"]) for r in rows),
        "system_failures": sum(bool(r.get("system_error")) for r in rows),
        "invalid_promised_halls": sum(len(r.get("invalid_promised_halls", [])) for r in rows),
        "latency_ms": {
            "cold_mean": round(sum(cold_ms) / n, 3) if n else 0.0,
            "warm_mean": round(sum(warm_ms) / n, 3) if n else 0.0,
        },
        "cost_per_run_usd": 0.0,  # both current systems run locally; a model baseline must report its own
        "rows": rows,
    }


def _commit() -> str:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        )
        dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout
        return out.stdout.strip() + ("-dirty" if dirty.strip() else "")
    except Exception:
        return "unknown"


def evaluate(manifest_path, systems=("kitproof", "slip_count")) -> dict:
    manifest, scenes = load_manifest(manifest_path)
    model = None
    if "single_prompt" in systems:
        from .model_baseline import describe_model
        model = describe_model()
    report = {
        "manifest": str(manifest_path),
        "set_name": set_name(manifest),
        "level": manifest.get("level", "decision"),
        "fingerprint": fingerprint(manifest_path),
        "commit": _commit(),
        "date": _dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "cache_state": "No saved response cache; local model runtime may reuse loaded weights and prompt prefixes" if "single_prompt" in systems else "none (local computation, no model calls)",
        "systems": [run_system(name, scenes) for name in systems],
    }
    if model:
        report["model_baseline"] = model
    return report


# --- Format check (runs no system) ------------------------------------------------------------

KINDS = ("clean", "duplicate", "ambiguous", "competing")


def check_manifest(path) -> list:
    """Return a list of format problems. Never runs KitProof or a baseline."""
    from .tools import parse_inputs  # parsing only: builds typed records, makes no decision

    problems = []
    try:
        manifest, scenes = load_manifest(path)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return [f"cannot load the manifest: {exc!r}"]
    ids = [entry["id"] for entry, _ in scenes]
    for dup in sorted({i for i in ids if ids.count(i) > 1}):
        problems.append(f"id {dup!r} is used more than once")
    declared = manifest.get("case_count")
    if declared is not None and declared != len(scenes):
        problems.append(f"case_count says {declared} but there are {len(scenes)} cases")
    for entry, payload in scenes:
        where = entry["id"]
        if entry.get("kind") not in KINDS:
            problems.append(f"{where}: kind {entry.get('kind')!r} is not one of {KINDS}")
        try:
            _, _, _, req, _ = parse_inputs(payload)
        except Exception as exc:  # report every malformed scene, not just the first
            problems.append(f"{where}: scene cannot be parsed: {exc!r}")
            continue
        halls = set(req.per_hall)
        exp = entry["expected"]
        for name in ("promised_halls", "must_not_be_ready"):
            value = exp.get(name, [])
            if not isinstance(value, list) or not set(value) <= halls:
                problems.append(f"{where}: expected {name} must list halls from the requirements")
        for alt in exp.get("alternatives", []):
            if not isinstance(alt, list) or not set(alt) <= halls:
                problems.append(f"{where}: each alternative promise must list halls from the requirements")
        if not isinstance(exp.get("needs_human_review"), bool):
            problems.append(f"{where}: human review flag must be true or false")
        checks = exp.get("acceptable_checks", [])
        if not isinstance(checks, list) or not all(isinstance(c, str) for c in checks):
            problems.append(f"{where}: acceptable checks must be a list of box IDs or stations")
    return problems


# --- Printing --------------------------------------------------------------------------------

def _fmt(r):
    return f"{r['num']}/{r['den']}"


def format_scorecard(report) -> str:
    lines = [
        f"Set: {report['set_name']}  (level: {report['level']})",
        f"Manifest fingerprint: {report['fingerprint']}",
        f"Commit: {report['commit']}   Date: {report['date']}   Python: {report['python']}",
        f"Cache: {report['cache_state']}",
        "",
    ]
    header = f"{'Measure':<34}" + "".join(f"{s['system']:>14}" for s in report["systems"])
    lines += [header, "-" * len(header)]
    measures = [
        ("Exact decisions", lambda s: _fmt(s["exact"])),
        ("False-ready halls (lower is better)", lambda s: _fmt(s["false_ready"])),
        ("Decisive coverage", lambda s: _fmt(s["decisive_coverage"])),
        ("Ambiguous scenes sent to review", lambda s: _fmt(s["sent_to_review"])),
        ("Useful next check named", lambda s: _fmt(s["next_check_ok"])),
        ("Promised units without evidence", lambda s: str(s["unsupported_units"])),
        ("Invented hall IDs", lambda s: str(s["invalid_promised_halls"])),
        ("System failures", lambda s: str(s["system_failures"])),
        ("Mean latency, first pass (ms)", lambda s: f"{s['latency_ms']['cold_mean']:.3f}"),
        ("Mean latency, second pass (ms)", lambda s: f"{s['latency_ms']['warm_mean']:.3f}"),
        ("Cost per run (USD)", lambda s: f"{s['cost_per_run_usd']:.2f}"),
    ]
    for label, get in measures:
        lines.append(f"{label:<34}" + "".join(f"{get(s):>14}" for s in report["systems"]))

    for s in report["systems"]:
        misses = [r for r in s["rows"] if not r["exact"] or r["false_ready"] or r["check_ok"] is False]
        if misses:
            lines += ["", f"Problems for {s['system']}:"]
            for r in misses:
                notes = []
                if not r["exact"]:
                    notes.append(f"expected {r['expected'] or 'neither'}, got {r['got'] or 'neither'}")
                    if r["needs_review"] and not r["flagged_review"]:
                        notes.append("required review not flagged")
                if r["false_ready"]:
                    notes.append(f"FALSE READY {r['false_ready']}")
                if r["check_ok"] is False:
                    notes.append("next check not among acceptable checks")
                lines.append(f"  {r['id']} ({r['kind']}): " + "; ".join(notes))
    return "\n".join(lines)


# --- CLI -------------------------------------------------------------------------------------

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python -m kitproof.evaluate")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="score systems on a manifest")
    run.add_argument("manifest")
    run.add_argument("--systems", default="kitproof,slip_count")
    run.add_argument("--out", help="also write the full report as JSON")
    fp = sub.add_parser("fingerprint", help="print the freeze fingerprint of a manifest")
    fp.add_argument("manifest")
    ck = sub.add_parser("check", help="check a manifest's format without running any system")
    ck.add_argument("manifest")
    args = parser.parse_args(argv)

    if args.cmd == "fingerprint":
        print(fingerprint(args.manifest))
        return 0

    if args.cmd == "check":
        problems = check_manifest(args.manifest)
        if problems:
            print(f"{len(problems)} problem(s):")
            for p in problems:
                print("  -", p)
            return 1
        manifest, scenes = load_manifest(args.manifest)
        kinds = {k: sum(1 for e, _ in scenes if e.get("kind") == k) for k in KINDS}
        print(f"OK: {len(scenes)} scenes, by kind {kinds}. No system was run.")
        print(f"Fingerprint: {fingerprint(args.manifest)}")
        return 0

    systems = [s.strip() for s in args.systems.split(",") if s.strip()]
    unknown = [s for s in systems if s not in SYSTEMS]
    if unknown:
        parser.error(f"unknown system(s) {unknown}; available: {sorted(SYSTEMS)}")
    report = evaluate(args.manifest, systems)
    print(format_scorecard(report))
    if args.out:
        pathlib.Path(args.out).write_text(json.dumps(report, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

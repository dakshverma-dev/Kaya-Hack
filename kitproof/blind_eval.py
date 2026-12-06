"""Run an existing frozen private benchmark; print aggregate results only."""
import argparse
import json
from pathlib import Path
from .evaluate import evaluate, fingerprint, check_manifest
from .model_baseline import describe_model

FROZEN = "3e77e6402ee07b091fd04fa6be70bf4ff4b67531018176bbff6f2fe062f32f44"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest")
    parser.add_argument("--expected-fingerprint", default=FROZEN)
    parser.add_argument("--private-out", default=".kitproof/blind-results-full.json")
    parser.add_argument("--public-out", default=".kitproof/blind-results-summary.json")
    parser.add_argument("--systems", default="kitproof,slip_count,single_prompt",
                        help="Comma-separated systems; omit single_prompt when no local model is installed")
    args = parser.parse_args(argv)
    path = Path(args.manifest)
    if not path.is_file():
        parser.error("The original private manifest is unavailable. No evaluation or replacement set was created")
    if fingerprint(path) != args.expected_fingerprint:
        parser.error("Frozen fingerprint mismatch. No system was run")
    if check_manifest(path):
        parser.error("Frozen manifest format check failed. No system was run")
    if Path(args.private_out).resolve() == Path(args.public_out).resolve():
        parser.error("Private and public output paths must differ")
    systems = tuple(name.strip() for name in args.systems.split(",") if name.strip())
    if not systems or set(systems) - {"kitproof", "slip_count", "single_prompt"}:
        parser.error("Choose systems from kitproof, slip_count and single_prompt")
    if "single_prompt" in systems:
        try:
            describe_model()
        except OSError as exc:
            parser.error(f"Local model baseline unavailable ({exc}). Start Ollama with gemma3:4b, "
                         "or rerun with --systems kitproof,slip_count. No system was run")
    report = evaluate(path, systems=systems)
    private = Path(args.private_out)
    private.parent.mkdir(parents=True, exist_ok=True)
    private.write_text(json.dumps(report, indent=2), encoding="utf-8")
    summary = {k: v for k, v in report.items() if k not in {"systems", "manifest"}}
    summary["systems"] = [{k: v for k, v in s.items() if k not in {"rows", "run_metadata"}}
                          for s in report["systems"]]
    summary["protocol"] = "Frozen before evaluation; first-pass accuracy; second-pass repeated-call timing; never tune on these answers"
    public = Path(args.public_out)
    public.parent.mkdir(parents=True, exist_ok=True)
    public.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

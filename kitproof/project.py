"""Local CSV import, snapshot assessment, upload registration and source lookup."""
import argparse
import json
import sys

from .store import Store


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".kitproof/kitproof.sqlite3")
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("import")
    p.add_argument("project")
    p.add_argument("directory")
    p = sub.add_parser("assess")
    p.add_argument("project")
    p.add_argument("snapshot")
    p = sub.add_parser("explain")
    p.add_argument("project")
    p.add_argument("old_snapshot")
    p.add_argument("new_snapshot")
    p = sub.add_parser("resolve")
    p.add_argument("project")
    p.add_argument("reference")
    p = sub.add_parser("observe")
    p.add_argument("project")
    p.add_argument("snapshot")
    p.add_argument("observation", help="JSON reading; source is assigned from the crop")
    p.add_argument("asset", help="Permissioned object-only crop")
    args = parser.parse_args(argv)
    try:
        with Store(args.db) as store:
            if args.command == "import":
                result = {"project": args.project, "snapshot": store.import_csv(args.project, args.directory)}
            elif args.command == "assess":
                result = store.assess(args.project, args.snapshot)
            elif args.command == "explain":
                result = store.compare(args.project, args.old_snapshot, args.new_snapshot)
            elif args.command == "observe":
                with open(args.observation, encoding="utf-8") as file:
                    reading = json.load(file)
                observation = store.register_observation(args.project, reading, args.asset)
                result = store.observe(args.project, args.snapshot, observation)
            else:
                result = store.resolve(args.project, args.reference)
        print(json.dumps(result, indent=2))
        return 0
    except (ValueError, OSError) as exc:
        print(json.dumps({"error": {"code": getattr(exc, "code", "invalid_input"),
                                    "message": str(exc)}}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())

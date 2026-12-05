"""Seed the labelled, synthetic two-hall replay. Safe to run repeatedly."""
import argparse
import json
from pathlib import Path

from .store import Store


def seed(database=".kitproof/kitproof.sqlite3", project="two-halls"):
    with Store(database) as store:
        imported = store.import_csv(project, Path(__file__).resolve().parent.parent / "fixtures" / "project")
        full = store.load(project, imported)
        reservation = full["reservations"]
        full["reservations"] = []
        j18 = store.save(project, full)
        initial = dict(full, observations=[o for o in full["observations"] if o["unit_id"] != "J18"])
        b_only = store.save(project, initial)
        reserved = store.save(project, dict(full, reservations=reservation))
        # Begin a photo demonstration without any typed carton sightings.
        # The dedicated rails keep their explicitly synthetic verified records.
        photo_start = store.save(project, dict(full, observations=[o for o in full["observations"]
                                                                  if o["unit_id"] not in {"J17", "J18", "J19"}]))
        return {"project": project, "evidence_mode": "synthetic_recorded_replay_no_photos",
                "snapshots": {"b_only": b_only, "j18": j18, "reserved_b": reserved,
                              "photo_start": photo_start}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", default=".kitproof/kitproof.sqlite3")
    parser.add_argument("--project", default="two-halls")
    args = parser.parse_args()
    print(json.dumps(seed(args.db, args.project), indent=2))


if __name__ == "__main__":
    main()

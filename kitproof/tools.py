"""The three KitProof tools as transport-agnostic functions.

These implement the MCP interface described in docs/ENGINEERING.md (prompts-and-docs branch) as plain
functions over JSON-shaped inputs, so the decision path is callable today with
zero third-party dependencies (see the `python -m kitproof.tools` CLI at the
bottom). `kitproof/mcp_server.py` binds these same functions to the `mcp==2.3.0`
server when that package is installed; nothing about the decision logic changes.

Every response carries a schema version, the findings with a source reference and
a confidence *basis* per finding (we deliberately do not attach a bare probability
number until a score is defined and measured -- see ENGINEERING), explicit review
requests, and, for a staging assessment, the single most useful next check,
chosen by simulating what each pending check could do to the plan.
"""

from __future__ import annotations

import json
import sys
from typing import Optional

from .models import Observation, StockEvent, Reservation, Requirements, Policy
from .eligibility import (
    resolve_eligibility,
    ELIGIBLE,
    CONTENTS_UNVERIFIED,
    UNREADABLE,
    DISPUTED_LOCATION,
    ISSUED_OUT,
    QUARANTINED_OUT,
    UNVERIFIED,
)
from .allocation import allocate

SCHEMA_VERSION = "kitproof.v0"

# Map an eligibility reason to the storekeeper-facing finding status and a rough
# effort rank for the check that could resolve it (lower = easier to perform).
_STATUS_LABEL = {
    ELIGIBLE: "located",
    CONTENTS_UNVERIFIED: "contents_unverified",
    UNREADABLE: "unreadable",
    DISPUTED_LOCATION: "disputed_location",
    ISSUED_OUT: "issued",
    QUARANTINED_OUT: "quarantined",
    UNVERIFIED: "unverified",
}
_CHECK_EFFORT = {CONTENTS_UNVERIFIED: 1, DISPUTED_LOCATION: 2, UNREADABLE: 3}


# --- Input parsing ---------------------------------------------------------------------------

def _as_observation(d) -> Observation:
    return Observation(
        event_id=d.get("event_id", ""),
        station=d.get("station", ""),
        image_hash=d.get("image_hash", ""),
        time=int(d.get("time", 0)),
        unit_id=d.get("unit_id"),
        evidence_quality=d.get("evidence_quality", "legible"),
        contents_accepted=bool(d.get("contents_accepted", False)),
        source=d.get("source", ""),
    )


def _as_event(d) -> StockEvent:
    return StockEvent(
        type=d["type"],
        unit_id=d["unit_id"],
        time=int(d.get("time", 0)),
        hall=d.get("hall"),
        source=d.get("source", ""),
    )


def _as_reservation(d) -> Reservation:
    return Reservation(unit_id=d["unit_id"], hall=d["hall"], source=d.get("source", ""))


def parse_inputs(payload: dict):
    """Parse a JSON-shaped project snapshot into decision-core objects."""
    observations = [_as_observation(o) for o in payload.get("observations", [])]
    events = [_as_event(e) for e in payload.get("events", [])]
    reservations = [_as_reservation(r) for r in payload.get("reservations", [])]
    req = Requirements(per_hall=dict(payload.get("requirements", {})))
    policy = Policy(priority=tuple(payload.get("priority", ())))
    return observations, events, reservations, req, policy


# --- Finding shaping -------------------------------------------------------------------------

def _finding(status) -> dict:
    return {
        "unit_id": status.unit_id,
        "status": _STATUS_LABEL.get(status.reason, status.reason),
        "location": status.location,
        "evidence": list(status.evidence),
        "confidence_basis": _basis(status),
        "requested_check": status.requested_check,
    }


def _basis(status) -> str:
    if status.reason == ELIGIBLE:
        return "legible label, accepted tally and an unambiguous current location"
    if status.reason == CONTENTS_UNVERIFIED:
        return "label legible but no accepted tally corroborates contents/quantity"
    if status.reason == DISPUTED_LOCATION:
        return "two locations recorded at the same time; current rack unresolved"
    if status.reason in (ISSUED_OUT, QUARANTINED_OUT):
        return "removed from available stock by a newer lifecycle event"
    if status.reason == UNREADABLE:
        return "label present but not readable in the available crop"
    return "insufficient evidence to promise this unit"


# --- Tool 1: observe_delivery ----------------------------------------------------------------

def observe_delivery(payload: dict) -> dict:
    """Resolve sightings into per-unit findings and the checks worth requesting.

    Does not allocate. Mirrors the per-observation resolution an Amber client gets
    back after uploading photos of a laydown area.
    """
    observations, events, _, _, _ = parse_inputs(payload)
    elig = resolve_eligibility(observations, events)
    findings = [_finding(s) for s in elig.units.values()]
    findings.sort(key=lambda f: (f["status"] != "located", f["unit_id"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "findings": findings,
        "eligible_units": sorted(elig.eligible_unit_ids),
        "review_requests": list(elig.requested_checks),
    }


# --- Tool 2: assess_staging ------------------------------------------------------------------

def _simulate_check_impact(elig, extra_unit, reservations, req, policy, base_chosen):
    """Would making `extra_unit` eligible change the proposal? Returns the new chosen halls."""
    hypothetical = set(elig.eligible_unit_ids) | {extra_unit}
    alloc = allocate(hypothetical, reservations, req, policy)
    return alloc.chosen_halls


def _next_useful_check(elig, reservations, req, policy, base_chosen) -> Optional[dict]:
    """Pick the lowest-effort check whose plausible outcome would change the plan.

    Implements ENGINEERING's rule: evaluate the plausible outcome of each possible
    check and prefer one that changes a relevant feasible plan; break ties by an
    explicit effort order. Falls back to the lowest-effort pending check.
    """
    candidates = []
    for status in elig.units.values():
        if status.eligible or status.requested_check is None:
            continue
        effort = _CHECK_EFFORT.get(status.reason, 5)
        changes = False
        if status.reason in (CONTENTS_UNVERIFIED, DISPUTED_LOCATION):
            new_chosen = _simulate_check_impact(
                elig, status.unit_id, reservations, req, policy, base_chosen
            )
            changes = set(new_chosen) != set(base_chosen)
        else:
            changes = True  # an unreadable label could resolve to a needed unit
        candidates.append((not changes, effort, status.unit_id, status))
    if not candidates:
        return None
    candidates.sort(key=lambda c: (c[0], c[1], c[2] or ""))
    best = candidates[0][3]
    return {
        "unit_id": best.unit_id,
        "station": best.location,
        "check": best.requested_check,
        "would_change_plan": not candidates[0][0],
        "reason": best.reason,
    }


def assess_staging(payload: dict) -> dict:
    """The staging decision: which halls can be promised a complete kit, with proof."""
    observations, events, reservations, req, policy = parse_inputs(payload)
    elig = resolve_eligibility(observations, events)
    alloc = allocate(elig.eligible_unit_ids, reservations, req, policy)

    halls = {}
    for hall, required in req.per_hall.items():
        promised = hall in alloc.chosen_halls
        halls[hall] = {
            "status": "ready" if promised else "not_ready",
            "required": required,
            "assigned_units": list(alloc.assignments.get(hall, ())),
            "gap": alloc.gaps.get(hall, 0),
        }

    findings = [_finding(s) for s in elig.units.values()]
    findings.sort(key=lambda f: (f["status"] != "located", f["unit_id"]))

    return {
        "schema_version": SCHEMA_VERSION,
        "proposal": {
            "promised_halls": list(alloc.chosen_halls),
            "assignments": {h: list(u) for h, u in alloc.assignments.items()},
        },
        "halls": halls,
        "single_hall_alternatives": list(alloc.alternatives),
        "human_review_required": alloc.human_tie,
        "tied_plans": [list(p) for p in alloc.tied_plans],
        "findings": findings,
        "eligible_units": sorted(elig.eligible_unit_ids),
        "review_requests": list(elig.requested_checks),
        "next_useful_check": _next_useful_check(
            elig, reservations, req, policy, alloc.chosen_halls
        ),
    }


# --- Tool 3: explain_change ------------------------------------------------------------------

def explain_change(old_payload: dict, new_payload: dict) -> dict:
    """Diff two snapshots: what changed in eligibility and in the staging proposal, and why."""
    before = assess_staging(old_payload)
    after = assess_staging(new_payload)

    before_elig = set(before["eligible_units"])
    after_elig = set(after["eligible_units"])
    gained = sorted(after_elig - before_elig)
    lost = sorted(before_elig - after_elig)

    before_halls = before["proposal"]["promised_halls"]
    after_halls = after["proposal"]["promised_halls"]

    reasons = []
    for u in gained:
        reasons.append(f"{u} became eligible (new corroborating evidence)")
    for u in lost:
        reasons.append(f"{u} is no longer eligible (newer event or lost corroboration)")
    if set(before_halls) != set(after_halls):
        reasons.append(
            f"proposal changed from {before_halls or 'neither'} to {after_halls or 'neither'}"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "eligibility_gained": gained,
        "eligibility_lost": lost,
        "before_proposal": before_halls,
        "after_proposal": after_halls,
        "reason": "; ".join(reasons) if reasons else "no change",
        "before": before,
        "after": after,
    }


# --- CLI (zero-dependency, works today) ------------------------------------------------------

_TOOLS = {
    "observe_delivery": lambda args: observe_delivery(_load(args[0])),
    "assess_staging": lambda args: assess_staging(_load(args[0])),
    "explain_change": lambda args: explain_change(_load(args[0]), _load(args[1])),
}


def _load(path_or_dash: str) -> dict:
    if path_or_dash == "-":
        return json.load(sys.stdin)
    with open(path_or_dash, "r", encoding="utf-8") as fh:
        return json.load(fh)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv or argv[0] not in _TOOLS:
        sys.stderr.write(
            "usage: python -m kitproof.tools "
            "<observe_delivery|assess_staging|explain_change> <input.json> [input2.json]\n"
            "       pass '-' to read a JSON snapshot from stdin\n"
        )
        return 2
    result = _TOOLS[argv[0]](argv[1:])
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

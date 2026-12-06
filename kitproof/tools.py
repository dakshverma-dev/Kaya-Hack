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
from dataclasses import replace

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
    UnitStatus,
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
_CHECK_EFFORT = {CONTENTS_UNVERIFIED: 1, DISPUTED_LOCATION: 2, UNVERIFIED: 2, UNREADABLE: 3}


def _resolve(payload, observations, events):
    result = resolve_eligibility(observations, events)
    checks = list(result.requested_checks)
    units = dict(result.units)
    # Member 4's baseline scenes also carry {"slip": {"count": N}}.
    # That aggregate claim is not a physical-unit record or acceptance evidence.
    slip = payload.get("slip", [])
    records = payload.get("tally", []) + (slip if isinstance(slip, list) else [])
    for unit in sorted({r["unit_id"] for r in records if r.get("unit_id")} - units.keys()):
        sources = tuple(sorted({r["source"] for r in records if r.get("unit_id") == unit}))
        check = "Find this physical unit and confirm its label, accepted tally and current rack"
        units[unit] = UnitStatus(unit, False, UNVERIFIED, evidence=sources, requested_check=check)
        checks.append({"unit_id": unit, "station": None, "check": check,
                       "reason": UNVERIFIED, "source": sources[0]})
    return replace(result, units=units, requested_checks=tuple(checks))


# --- Input parsing ---------------------------------------------------------------------------

def _as_observation(d) -> Observation:
    return Observation(
        event_id=d.get("event_id", ""),
        station=d.get("station", ""),
        image_hash=d.get("image_hash", ""),
        time=d.get("time", 0),
        unit_id=d.get("unit_id"),
        evidence_quality=d.get("evidence_quality", "legible"),
        contents_accepted=d.get("contents_accepted", False),
        source=d.get("source", ""),
        item_id=d.get("item_id", "C"),
        acceptance_sources=tuple(d.get("acceptance_sources", ())),
    )


def _as_event(d) -> StockEvent:
    return StockEvent(
        type=d["type"],
        unit_id=d["unit_id"],
        time=d.get("time", 0),
        hall=d.get("hall"),
        source=d.get("source", ""),
    )


def _as_reservation(d) -> Reservation:
    return Reservation(unit_id=d["unit_id"], hall=d["hall"], source=d.get("source", ""))


def parse_inputs(payload: dict):
    """Parse a JSON-shaped project snapshot into decision-core objects."""
    for obs in payload.get("observations", []):
        if type(obs.get("contents_accepted", False)) is not bool:
            raise ValueError("contents_accepted must be a JSON boolean")
        if type(obs.get("time", 0)) is not int:
            raise ValueError("Observation time must be an integer tick")
    observations = [_as_observation(o) for o in payload.get("observations", [])]
    events = [_as_event(e) for e in payload.get("events", [])]
    reservations = [_as_reservation(r) for r in payload.get("reservations", [])]
    reservations += [Reservation(e.unit_id, e.hall, e.source)
                     for e in events if e.type == "reserved" and e.hall]
    req = Requirements(per_hall=dict(payload.get("requirements", {})))
    policy = Policy(priority=tuple(payload.get("priority", ())),
                    groups=tuple(tuple(g) for g in payload.get("priority_groups", ())))
    return observations, events, reservations, req, policy


# --- Finding shaping -------------------------------------------------------------------------

def _finding(status, observations) -> dict:
    sightings = [o for o in observations if o.unit_id == status.unit_id and o.evidence_quality == "legible"]
    checks = {
        "identity": bool(sightings),
        "accepted_contents": bool(sightings) and any(o.contents_accepted for o in sightings)
                             and len({o.item_id for o in sightings}) == 1,
        "current_location": bool(sightings) and bool(status.location)
                            and status.reason != DISPUTED_LOCATION,
    }
    score = round(100 * sum(checks.values()) / 3, 1)
    return {
        "unit_id": status.unit_id,
        "status": _STATUS_LABEL.get(status.reason, status.reason),
        "location": status.location,
        "evidence": list(status.evidence),
        "confidence_basis": _basis(status),
        "requested_check": status.requested_check,
        "confidence_score": score,
        "evidence_checks": checks,
    }


def _confidence(findings, observations):
    scores = [f["confidence_score"] for f in findings]
    scores += [0 for o in observations if o.unit_id is None]
    return {"score": round(sum(scores) / len(scores), 1) if scores else 0.0,
            "scale": "0-100", "kind": "evidence_completeness",
            "definition": "Equal-weight identity, accepted contents and current location checks; mean across units and unknown labels",
            "calibrated_probability": False,
            "scope": "Input evidence coverage, not likelihood that the decision is correct",
            "availability": "Holds, issues, reservations and the complete BOM still gate every proposal"}


def _basis(status) -> str:
    if status.reason == ELIGIBLE:
        return "legible label, accepted tally and an unambiguous current location"
    if status.reason == CONTENTS_UNVERIFIED:
        return "label legible but no accepted tally corroborates contents/quantity"
    if status.reason == DISPUTED_LOCATION:
        return "current rack is missing or conflicting; location unresolved"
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
    elig = _resolve(payload, observations, events)
    findings = [_finding(s, observations) for s in elig.units.values()]
    findings.sort(key=lambda f: (f["status"] != "located", f["unit_id"]))
    return {
        "schema_version": SCHEMA_VERSION,
        "confidence": _confidence(findings, observations),
        "findings": findings,
        "eligible_units": sorted(elig.eligible_unit_ids),
        "review_requests": list(elig.requested_checks),
    }


# --- Tool 2: assess_staging ------------------------------------------------------------------

def _next_useful_check(elig, reservations, req, policy, unit_items=None) -> Optional[dict]:
    """Pick the lowest-effort check whose plausible outcome would change the plan.

    Implements ENGINEERING's rule: evaluate the plausible outcome of each possible
    check and prefer one that changes a relevant feasible plan; break ties by an
    explicit effort order. Falls back to the lowest-effort pending check.
    """
    candidates = []
    base = allocate(elig.eligible_unit_ids, reservations, req, policy, unit_items)
    for check in elig.requested_checks:
        unit = check.get("unit_id")
        changes = False
        # Unknown identity can resolve to an existing unit. Never assert a new unit.
        if unit and unit in elig.units and check["reason"] != UNREADABLE:
            hypothetical = allocate(set(elig.eligible_unit_ids) | {unit}, reservations,
                                    req, policy, unit_items)
            changes = (hypothetical.chosen_halls != base.chosen_halls
                       or hypothetical.tied_plans != base.tied_plans)
        result = dict(check, would_change_plan=changes)
        if check["reason"] == UNREADABLE:
            result["impact_basis"] = "Identity is unknown; the crop may show an existing unit"
        candidates.append((not changes, _CHECK_EFFORT.get(check["reason"], 5),
                           unit or "", check.get("source", ""), result))
    if not candidates:
        return None
    candidates.sort(key=lambda c: c[:4])
    return candidates[0][4]


def assess_staging(payload: dict) -> dict:
    """The staging decision: which halls can be promised a complete kit, with proof."""
    observations, events, reservations, req, policy = parse_inputs(payload)
    elig = _resolve(payload, observations, events)
    unit_items = {o.unit_id: o.item_id for o in observations if o.unit_id}
    for row in payload.get("tally", []):
        unit_items.setdefault(row["unit_id"], row["item_id"])
    alloc = allocate(elig.eligible_unit_ids, reservations, req, policy, unit_items)

    halls = {}
    for hall, required in req.per_hall.items():
        promised = hall in alloc.chosen_halls
        halls[hall] = {
            "status": "ready" if promised else ("review" if alloc.human_tie else "not_ready"),
            "required": required,
            "assigned_units": list(alloc.assignments.get(hall, ())),
            "picks": [{"unit_id": unit, "item_id": unit_items[unit], "quantity": 1,
                       "station": elig.units[unit].location,
                       "evidence": list(elig.units[unit].evidence)}
                      for unit in alloc.assignments.get(hall, ())],
            "gap": alloc.gaps.get(hall, 0),
        }

    findings = [_finding(s, observations) for s in elig.units.values()]
    findings.sort(key=lambda f: (f["status"] != "located", f["unit_id"]))

    return {
        "schema_version": SCHEMA_VERSION,
        "confidence": _confidence(findings, observations),
        "proposal": {
            "promised_halls": list(alloc.chosen_halls),
            "assignments": {h: list(u) for h, u in alloc.assignments.items()},
        },
        "halls": halls,
        "single_hall_alternatives": list(alloc.alternatives),
        "human_review_required": alloc.human_tie or bool(elig.requested_checks),
        "tied_plans": [list(p) for p in alloc.tied_plans],
        "findings": findings,
        "eligible_units": sorted(elig.eligible_unit_ids),
        "review_requests": list(elig.requested_checks),
        "next_useful_check": _next_useful_check(
            elig, reservations, req, policy, unit_items
        ),
    }


def simulate_check(payload: dict, unit_id: str) -> dict:
    """Show what the plan would become if one pending check on a known unit passed.

    Read-only and advisory: nothing is saved and no unit becomes eligible. Only a
    unit that the evidence already names can be simulated; an unreadable label
    could be any unit, so it never gains stock even hypothetically.
    """
    observations, events, reservations, req, policy = parse_inputs(payload)
    elig = _resolve(payload, observations, events)
    if not isinstance(unit_id, str) or unit_id not in elig.units:
        raise ValueError("Simulate a physical unit that already appears in the evidence")
    status = elig.units[unit_id]
    unit_items = {o.unit_id: o.item_id for o in observations if o.unit_id}
    for row in payload.get("tally", []):
        unit_items.setdefault(row["unit_id"], row["item_id"])
    before = allocate(elig.eligible_unit_ids, reservations, req, policy, unit_items)
    if status.eligible or status.reason in (ISSUED_OUT, QUARANTINED_OUT):
        after = before
    else:
        after = allocate(set(elig.eligible_unit_ids) | {unit_id}, reservations, req, policy, unit_items)
    return {
        "schema_version": SCHEMA_VERSION,
        "mode": "hypothetical",
        "unit_id": unit_id,
        "current_status": _STATUS_LABEL.get(status.reason, status.reason),
        "check": status.requested_check,
        "simulable": not status.eligible and status.reason not in (ISSUED_OUT, QUARANTINED_OUT),
        "before": {"promised_halls": list(before.chosen_halls), "tied_plans": [list(p) for p in before.tied_plans]},
        "after": {"promised_halls": list(after.chosen_halls), "tied_plans": [list(p) for p in after.tied_plans],
                  "assignments": {h: list(u) for h, u in after.assignments.items()}},
        "would_change_plan": (before.chosen_halls != after.chosen_halls or before.tied_plans != after.tied_plans),
        "note": "Hypothetical only. Nothing is saved; the unit still needs the real check.",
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
    for field, label in (("requirements", "BOM"), ("priority", "shift priority"),
                         ("priority_groups", "shift priority groups"),
                         ("reservations", "reservations"), ("events", "stock events")):
        if old_payload.get(field) != new_payload.get(field):
            reasons.append(f"{label} changed")
    for u in gained:
        reasons.append(f"{u} became eligible (new corroborating evidence)")
    for u in lost:
        reasons.append(f"{u} is no longer eligible (newer event or lost corroboration)")
    old_findings = {f["unit_id"]: f for f in before["findings"]}
    for finding in after["findings"]:
        previous = old_findings.get(finding["unit_id"])
        if previous and previous["location"] != finding["location"]:
            reasons.append(f"{finding['unit_id']} location changed from {previous['location']} to {finding['location']}")
    if before["proposal"]["assignments"] != after["proposal"]["assignments"] and before_halls == after_halls:
        reasons.append("assigned physical units changed")
    if set(before_halls) != set(after_halls):
        reasons.append(
            f"proposal changed from {before_halls or 'neither'} to {after_halls or 'neither'}"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "confidence": after["confidence"],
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

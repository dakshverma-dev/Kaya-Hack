"""Turn raw evidence into the set of units that may enter a staging proposal.

This is where KitProof earns its name: a unit becomes *eligible* only when the
evidence actually supports it. A signed slip alone never qualifies a unit; an
unreadable label, an unverified tally, a disputed location, or a newer issue/hold
removes a unit and -- where useful -- produces a specific check a storekeeper can
perform. Replay is idempotent and a newer valid event always wins.

Implements the stock rules in docs/ENGINEERING.md (prompts-and-docs branch) and the abstention cases in
docs/EVALUATION.md (prompts-and-docs branch). Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .models import (
    Observation,
    StockEvent,
    LEGIBLE,
    ISSUED,
    QUARANTINED,
    RELEASED,
    TRANSFERRED,
)


# Exclusion reasons (also used as the human-facing basis for a requested check).
ELIGIBLE = "eligible"
UNVERIFIED = "unverified"                 # no legible, contents-accepted sighting exists
CONTENTS_UNVERIFIED = "contents_unverified"  # label readable but contents/qty not accepted
UNREADABLE = "unreadable"                 # only unreadable/ambiguous sightings resolve here
DISPUTED_LOCATION = "disputed_location"   # conflicting equal-time locations
ISSUED_OUT = "issued"                     # a newer issue removed it from available stock
QUARANTINED_OUT = "quarantined"           # a newer hold removed it from available stock


@dataclass(frozen=True)
class UnitStatus:
    unit_id: str
    eligible: bool
    reason: str
    location: Optional[str] = None
    evidence: tuple = field(default_factory=tuple)        # source references
    requested_check: Optional[str] = None                 # one check that could change this


@dataclass(frozen=True)
class EligibilityResult:
    units: dict                      # unit_id -> UnitStatus
    eligible_unit_ids: frozenset
    requested_checks: tuple          # list of dicts: unit_id?, station?, check, reason, source

    def status(self, unit_id: str) -> Optional[UnitStatus]:
        return self.units.get(unit_id)


def _latest_lifecycle_reason(events_for_unit) -> Optional[str]:
    """Return 'issued'/'quarantined' if the newest lifecycle event removes the unit, else None.

    A later RELEASED cancels a prior QUARANTINED. ISSUED is terminal for availability.
    Ties at equal time resolve conservatively to removal (we never promise disputed stock).
    """
    lifecycle = [e for e in events_for_unit if e.type in (ISSUED, QUARANTINED, RELEASED)]
    if not lifecycle:
        return None
    if any(e.type == ISSUED for e in lifecycle):
        return ISSUED_OUT
    newest_time = max(e.time for e in lifecycle)
    newest = [e for e in lifecycle if e.time == newest_time]
    types = {e.type for e in newest}
    if ISSUED in types:
        return ISSUED_OUT
    if QUARANTINED in types:
        return QUARANTINED_OUT
    # newest lifecycle event(s) are RELEASED -> not removed on this axis
    return None


def resolve_eligibility(
    observations,
    events=(),
) -> EligibilityResult:
    """Resolve sightings + events into eligible units, statuses and requested checks.

    Dedup is by physical unit id (replayed/duplicate photos of one unit count once).
    """
    observations = list(observations)
    events = list(events)

    units: dict = {}
    requested_checks: list = []

    # 1) Unresolved sightings (unreadable / ambiguous / no unit id) -> a specific check,
    #    but they never create a unit or increment stock.
    for obs in observations:
        if obs.unit_id is None or obs.evidence_quality != LEGIBLE:
            requested_checks.append(
                {
                    "unit_id": obs.unit_id,
                    "station": obs.station,
                    "check": "Get a readable close crop of the unit label at this station",
                    "reason": UNREADABLE,
                    "source": obs.source,
                }
            )

    # 2) Group legible, resolved sightings by physical unit id.
    by_unit: dict = {}
    for obs in observations:
        if obs.unit_id is not None and obs.evidence_quality == LEGIBLE:
            by_unit.setdefault(obs.unit_id, []).append(obs)

    events_by_unit: dict = {}
    for ev in events:
        events_by_unit.setdefault(ev.unit_id, []).append(ev)

    for unit_id, sightings in by_unit.items():
        unit_events = events_by_unit.get(unit_id, [])
        sources = tuple(dict.fromkeys(
            [o.source for o in sightings if o.source]
            + [s for o in sightings for s in o.acceptance_sources]
            + [e.source for e in unit_events if e.source]
        ))

        # Current location = station of the newest sighting/transfer. A late older photo
        # cannot move the unit backward; conflicting equal-time locations are disputed.
        located = [(o.time, o.station, o.source) for o in sightings]
        located += [
            (e.time, e.hall, e.source)
            for e in unit_events
            if e.type == TRANSFERRED and e.hall is not None
        ]
        newest_time = max(t for t, _, _ in located)
        newest_stations = {s for t, s, _ in located if t == newest_time}
        location = next(iter(newest_stations)) if len(newest_stations) == 1 else None
        location = location or None

        # Contents must be corroborated by an accepted tally on at least one sighting.
        contents_ok = any(o.contents_accepted for o in sightings)

        lifecycle = _latest_lifecycle_reason(unit_events)

        if lifecycle is not None:
            reason, eligible, check = lifecycle, False, None
        elif location is None:
            reason, eligible, check = (
                DISPUTED_LOCATION,
                False,
                "Confirm the unit's current rack; the latest location is missing or conflicting",
            )
        elif len({o.item_id for o in sightings}) != 1:
            reason, eligible, check = (
                CONTENTS_UNVERIFIED, False,
                "Confirm the project item against the accepted tally; sightings disagree",
            )
        elif not contents_ok:
            reason, eligible, check = (
                CONTENTS_UNVERIFIED,
                False,
                "Verify accepted contents and quantity against the tally for this unit",
            )
        else:
            reason, eligible, check = ELIGIBLE, True, None

        status = UnitStatus(
            unit_id=unit_id,
            eligible=eligible,
            reason=reason,
            location=location,
            evidence=sources,
            requested_check=check,
        )
        units[unit_id] = status
        if check is not None:
            requested_checks.append(
                {
                    "unit_id": unit_id,
                    "station": location,
                    "check": check,
                    "reason": reason,
                    "source": sources[0] if sources else "",
                }
            )

    eligible_ids = frozenset(u for u, s in units.items() if s.eligible)
    return EligibilityResult(
        units=units,
        eligible_unit_ids=eligible_ids,
        requested_checks=tuple(requested_checks),
    )

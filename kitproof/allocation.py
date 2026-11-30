"""Reservation-aware staging allocation.

Given the set of *eligible* units (already filtered by eligibility.py), confirmed
reservations, the per-hall requirement and the shift priority, decide which halls
can each be promised a complete kit at the same time. The rule set (from
docs/ENGINEERING.md (prompts-and-docs branch) / docs/PRD.md (prompts-and-docs branch)):

  * maximise the number of complete halls, then apply the documented priority;
  * a reservation contributes only to its own hall, and survives replanning;
  * each physical unit is used at most once across the whole proposal;
  * a consequential tie the policy cannot break is handed to a person.

A generalisation of fixtures/check_example.py: requirements and priority are
inputs, and the result carries the per-hall assignment and the single-hall
alternatives. Standard library only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations

from .models import Requirements, Policy, Reservation


@dataclass(frozen=True)
class Allocation:
    chosen_halls: tuple                 # halls promised a complete kit, simultaneously
    assignments: dict                   # hall -> tuple of unit_ids backing it
    gaps: dict                          # hall -> remaining shortfall if it were added
    alternatives: tuple                 # halls individually feasible on their own
    human_tie: bool                     # True when >1 distinct best plan ties under policy
    tied_plans: tuple = field(default_factory=tuple)  # the tying hall-sets, if human_tie


def _reservation_map(reservations, eligible):
    """unit_id -> hall, restricted to reservations whose unit is actually eligible.

    A reservation to a unit we cannot verify does not conjure free stock; it simply
    cannot be drawn on until the unit becomes eligible.
    """
    out = {}
    for r in reservations:
        if isinstance(r, Reservation):
            unit_id, hall = r.unit_id, r.hall
        else:  # allow a plain (unit_id, hall) mapping
            unit_id, hall = r
        if unit_id in eligible:
            out[unit_id] = hall
    return out


def _free_need(halls, requirements, reserved_counts):
    """Units that must come from the free pool for this hall-set (reserved units count first)."""
    need = 0
    for hall in halls:
        req = requirements.per_hall.get(hall, 0)
        need += max(0, req - reserved_counts.get(hall, 0))
    return need


def _ordered_halls(requirements, policy):
    ranked = [h for h in policy.priority if h in requirements.per_hall]
    rest = sorted(h for h in requirements.per_hall if h not in policy.priority)
    return tuple(ranked + rest)


def _plan_key(halls, ordered):
    """Bigger is better: more complete halls first, then higher-priority halls included."""
    halls = set(halls)
    return (len(halls), tuple(1 if h in halls else 0 for h in ordered))


def allocate(eligible_unit_ids, reservations, requirements: Requirements, policy: Policy) -> Allocation:
    eligible = set(eligible_unit_ids)
    reserved = _reservation_map(reservations, eligible)
    reserved_counts = {}
    for hall in reserved.values():
        reserved_counts[hall] = reserved_counts.get(hall, 0) + 1

    free_units = sorted(eligible - set(reserved))
    all_halls = list(requirements.per_hall.keys())
    ordered = _ordered_halls(requirements, policy)

    feasible = []
    for size in range(len(all_halls) + 1):
        for halls in combinations(all_halls, size):
            if _free_need(halls, requirements, reserved_counts) <= len(free_units):
                feasible.append(halls)

    best_key = max((_plan_key(h, ordered) for h in feasible), default=(0, ()))
    best_plans = [h for h in feasible if _plan_key(h, ordered) == best_key]
    chosen = best_plans[0] if best_plans else ()
    human_tie = len(best_plans) > 1

    # Single-hall plans that are feasible on their own (distinct from the joint commitment).
    alternatives = tuple(
        h[0] for h in feasible if len(h) == 1 and _free_need(h, requirements, reserved_counts) <= len(free_units)
    )

    # Build a concrete assignment for the chosen halls: reserved units to their hall first,
    # then free units filled in priority order, deterministically.
    assignments = {}
    pool = list(free_units)
    for hall in sorted(chosen, key=lambda h: ordered.index(h) if h in ordered else len(ordered)):
        backing = [u for u, hh in reserved.items() if hh == hall]
        need = max(0, requirements.per_hall.get(hall, 0) - len(backing))
        backing += [pool.pop(0) for _ in range(need) if pool]
        assignments[hall] = tuple(backing)

    gaps = {}
    for hall in all_halls:
        if hall not in chosen:
            held = len([u for u, hh in reserved.items() if hh == hall])
            gaps[hall] = max(0, requirements.per_hall.get(hall, 0) - held - len(free_units))

    return Allocation(
        chosen_halls=tuple(chosen),
        assignments=assignments,
        gaps=gaps,
        alternatives=alternatives,
        human_tie=human_tie,
        tied_plans=tuple(best_plans) if human_tie else (),
    )

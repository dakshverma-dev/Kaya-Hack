"""Enumerate complete multi-item plans without reusing stock or breaking reservations."""
from dataclasses import dataclass, field
from itertools import combinations

from .models import Requirements, Policy, Reservation


@dataclass(frozen=True)
class Allocation:
    chosen_halls: tuple
    assignments: dict
    gaps: dict
    alternatives: tuple
    human_tie: bool
    tied_plans: tuple = field(default_factory=tuple)


def _reservation_map(reservations, eligible):
    out = {}
    for reservation in reservations:
        unit, hall = ((reservation.unit_id, reservation.hall)
                      if isinstance(reservation, Reservation) else reservation)
        if unit in out and out[unit] != hall:
            raise ValueError(f"Conflicting reservations for {unit}; confirm its owner")
        out[unit] = hall
    return {unit: hall for unit, hall in out.items() if unit in eligible}


def allocate(eligible_unit_ids, reservations, requirements: Requirements,
             policy: Policy, unit_items=None) -> Allocation:
    eligible = set(eligible_unit_ids)
    items = unit_items or {unit: "C" for unit in eligible}
    reserved = _reservation_map(reservations, eligible)
    free = sorted(eligible - set(reserved))
    halls = sorted(requirements.halls())
    ranked = list(policy.priority) + [h for group in policy.groups for h in group]
    ordered = list(dict.fromkeys(h for h in ranked if h in halls))
    ordered += [h for h in halls if h not in ordered]

    def assign(plan):
        pool = list(free)
        picks = {}
        for hall in (h for h in ordered if h in plan):
            picks[hall] = []
            for item, amount in sorted(requirements.lines(hall).items()):
                held = sorted(u for u, owner in reserved.items()
                              if owner == hall and items.get(u) == item)
                selected = held[:amount]
                needed = amount - len(selected)
                candidates = [u for u in pool if items.get(u) == item]
                if len(candidates) < needed:
                    return None
                selected += candidates[:needed]
                pool = [u for u in pool if u not in selected]
                picks[hall].extend(selected)
        return {hall: tuple(units) for hall, units in picks.items()}

    feasible = []
    for count in range(len(halls) + 1):
        for plan in combinations(halls, count):
            if assign(plan) is not None:
                feasible.append(plan)

    def score(plan):
        # Unranked halls share a priority; sorting only makes output deterministic.
        groups = policy.groups or tuple((h,) for h in dict.fromkeys(policy.priority))
        return len(plan), tuple(sum(h in plan for h in group) for group in groups)

    best = max(map(score, feasible))
    tied = [plan for plan in feasible if score(plan) == best]
    human_tie = len(tied) > 1
    # A consequential tie is advisory: return all choices without promising one.
    chosen = () if human_tie else tied[0]
    assignments = assign(chosen)
    used = {u for units in assignments.values() for u in units}
    gaps = {}
    for hall in halls:
        if hall in chosen:
            continue
        gap = 0
        for item, amount in requirements.lines(hall).items():
            available = sum(items.get(u) == item for u in eligible - used
                            if u not in reserved or reserved[u] == hall)
            gap += max(0, amount - available)
        gaps[hall] = gap
    return Allocation(chosen, assignments, gaps,
                      tuple(h for h in halls if assign((h,)) is not None),
                      human_tie, tuple(tied) if human_tie else ())

"""Enumerate complete multi-item plans without reusing stock or breaking reservations."""
from dataclasses import dataclass, field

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


class PlanTooLarge(ValueError):
    code = "plan_too_large"


# Upper bound on search nodes per allocation. The exact search below explores far
# fewer nodes than full enumeration, but a hostile import must not stall the server.
NODE_BUDGET = 400_000
MAX_TIED_PLANS = 64


def _best_plans(halls, requirements, reserved, items, free, score, groups=(), order=None):
    """Return every feasible plan with the best score, in combinations() order.

    Units of one project item are interchangeable, and reservations are fixed, so
    a plan is feasible exactly when, for every item, the units its halls still need
    after their own reservations fit inside the free pool. Feasibility is therefore
    monotone: a superset of an infeasible plan is infeasible. A depth-first search
    with that prune, plus a size bound, finds the same optimum as full enumeration.
    """
    capacity = {}
    for unit in free:
        capacity[items.get(unit)] = capacity.get(items.get(unit), 0) + 1
    demand = {}
    for hall in halls:
        need = {}
        for item, amount in requirements.lines(hall).items():
            held = sum(1 for u, owner in reserved.items() if owner == hall and items.get(u) == item)
            if amount - held > 0:
                need[item] = amount - held
        demand[hall] = need
    best, plans, nodes = None, [], 0
    used = {}
    chosen = []
    # Visit halls in priority order so the best plan of each size is met early,
    # and bound each branch by the best score it could still reach.
    sequence = [h for h in (order or halls) if h in demand]
    needed_items = {item for need in demand.values() for item in need}
    capacity_items = [(item, capacity.get(item, 0)) for item in sorted(needed_items, key=str)]
    group_of = {h: g for g, group in enumerate(groups) for h in group}
    current = [0] * len(groups)
    left = [[0] * len(groups) for _ in range(len(sequence) + 1)]
    for i in range(len(sequence) - 1, -1, -1):
        left[i] = list(left[i + 1])
        if sequence[i] in group_of:
            left[i][group_of[sequence[i]]] += 1

    def visit(index):
        nonlocal best, plans, nodes
        nodes += 1
        if nodes > NODE_BUDGET:
            raise PlanTooLarge("This project has too many crews to plan at once; "
                               "set a strict shift priority or request specific crews")
        if best is not None:
            # Each item alone bounds how many more halls any completion can add:
            # the cheapest remaining halls that fit the units of that item left.
            rest = sequence[index:]
            more = len(rest)
            for item, total in capacity_items:
                room = total - used.get(item, 0)
                fit = 0
                for cost in sorted(demand[h].get(item, 0) for h in rest):
                    if cost > room:
                        break
                    room -= cost
                    fit += 1
                more = min(more, fit)
            optimistic = (len(chosen) + more,
                          tuple(c + r for c, r in zip(current, left[index])))
            if optimistic < best:
                return
        if index == len(sequence):
            plan = tuple(sorted(chosen, key=halls.index))
            value = score(plan)
            if best is None or value > best:
                best, plans = value, [plan]
            elif value == best:
                plans.append(plan)
                if len(plans) > MAX_TIED_PLANS:
                    raise PlanTooLarge("Too many equal-priority plans to list; set a shift priority")
            return
        hall = sequence[index]
        need = demand[hall]
        group = group_of.get(hall)
        if all(used.get(item, 0) + n <= capacity.get(item, 0) for item, n in need.items()):
            for item, n in need.items():
                used[item] = used.get(item, 0) + n
            chosen.append(hall)
            if group is not None:
                current[group] += 1
            visit(index + 1)
            if group is not None:
                current[group] -= 1
            chosen.pop()
            for item, n in need.items():
                used[item] -= n
        visit(index + 1)

    visit(0)
    return sorted(plans, key=lambda plan: (len(plan), [halls.index(h) for h in plan]))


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

    # Units of one item are interchangeable; bucket them once instead of rescanning the pool.
    free_by_item = {}
    for unit in free:  # already sorted, so each bucket stays sorted
        free_by_item.setdefault(items.get(unit), []).append(unit)
    held_by = {}
    for unit, owner in sorted(reserved.items()):
        held_by.setdefault((owner, items.get(unit)), []).append(unit)

    def assign(plan):
        taken = {}
        picks = {}
        for hall in (h for h in ordered if h in plan):
            picks[hall] = []
            for item, amount in sorted(requirements.lines(hall).items()):
                selected = held_by.get((hall, item), [])[:amount]
                needed = amount - len(selected)
                bucket = free_by_item.get(item, [])
                start = taken.get(item, 0)
                if len(bucket) - start < needed:
                    return None
                selected = selected + bucket[start:start + needed]
                taken[item] = start + needed
                picks[hall].extend(selected)
        return {hall: tuple(units) for hall, units in picks.items()}

    # Unranked halls share a priority; sorting only makes output deterministic.
    groups = policy.groups or tuple((h,) for h in dict.fromkeys(policy.priority))

    def score(plan):
        return len(plan), tuple(sum(h in plan for h in group) for group in groups)

    if len(halls) > 400:
        raise PlanTooLarge("KitProof plans up to 400 crews at a time; request specific crews")
    tied = _best_plans(halls, requirements, reserved, items, free, score, groups, ordered)
    human_tie = len(tied) > 1
    # A consequential tie is advisory: return all choices without promising one.
    chosen = () if human_tie else tied[0]
    assignments = assign(chosen)
    used = {u for units in assignments.values() for u in units}
    free_left, owned_left = {}, {}
    for unit in eligible - used:
        item = items.get(unit)
        if unit in reserved:
            owned_left[(reserved[unit], item)] = owned_left.get((reserved[unit], item), 0) + 1
        else:
            free_left[item] = free_left.get(item, 0) + 1
    gaps = {}
    for hall in halls:
        if hall in chosen:
            continue
        gap = 0
        for item, amount in requirements.lines(hall).items():
            available = free_left.get(item, 0) + owned_left.get((hall, item), 0)
            gap += max(0, amount - available)
        gaps[hall] = gap
    return Allocation(chosen, assignments, gaps,
                      tuple(h for h in halls if assign((h,)) is not None),
                      human_tie, tuple(tied) if human_tie else ())

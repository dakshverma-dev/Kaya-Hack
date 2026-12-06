"""The pruned plan search must match full enumeration and stay fast on large imports."""
import random
import time
import unittest
from itertools import combinations

from kitproof.allocation import PlanTooLarge, allocate
from kitproof.models import Policy, Requirements


def brute_force(eligible, reservations, requirements, policy, items):
    """The original exhaustive search, kept here as the reference answer."""
    reserved = dict(reservations)
    reserved = {u: h for u, h in reserved.items() if u in eligible}
    free = sorted(set(eligible) - set(reserved))
    halls = sorted(requirements.halls())
    ranked = list(policy.priority) + [h for group in policy.groups for h in group]
    ordered = list(dict.fromkeys(h for h in ranked if h in halls))
    ordered += [h for h in halls if h not in ordered]

    def feasible(plan):
        pool = list(free)
        for hall in (h for h in ordered if h in plan):
            for item, amount in sorted(requirements.lines(hall).items()):
                held = [u for u, owner in reserved.items() if owner == hall and items.get(u) == item]
                needed = amount - len(held[:amount])
                candidates = [u for u in pool if items.get(u) == item]
                if len(candidates) < needed:
                    return False
                pool = [u for u in pool if u not in candidates[:needed]]
        return True

    groups = policy.groups or tuple((h,) for h in dict.fromkeys(policy.priority))

    def score(plan):
        return len(plan), tuple(sum(h in plan for h in group) for group in groups)

    plans = [p for n in range(len(halls) + 1) for p in combinations(halls, n) if feasible(p)]
    best = max(map(score, plans))
    tied = [p for p in plans if score(p) == best]
    return (() if len(tied) > 1 else tied[0]), (tuple(tied) if len(tied) > 1 else ())


class SearchMatchesEnumeration(unittest.TestCase):
    def test_random_instances_match_the_reference(self):
        rng = random.Random(7)
        checked = 0
        for _ in range(2500):
            hall_ids = [f"H{i}" for i in range(rng.randint(1, 6))]
            item_ids = ["C", "R", "P"][: rng.randint(1, 3)]
            per_hall = {h: {i: rng.randint(1, 2) for i in rng.sample(item_ids, rng.randint(1, len(item_ids)))}
                        for h in hall_ids}
            units = {f"J{n}": rng.choice(item_ids) for n in range(rng.randint(0, 9))}
            eligible = set(rng.sample(sorted(units), rng.randint(0, len(units))))
            reservations = [(u, rng.choice(hall_ids)) for u in rng.sample(sorted(units), rng.randint(0, min(3, len(units))))]
            mode = rng.random()
            if mode < 0.4:
                policy = Policy(priority=tuple(rng.sample(hall_ids, len(hall_ids))))
            elif mode < 0.7:
                split = rng.randint(0, len(hall_ids))
                shuffled = rng.sample(hall_ids, len(hall_ids))
                policy = Policy(groups=tuple(g for g in (tuple(shuffled[:split]), tuple(shuffled[split:])) if g))
            else:
                policy = Policy()
            requirements = Requirements(per_hall)
            expected = brute_force(eligible, reservations, requirements, policy, units)
            actual = allocate(eligible, reservations, requirements, policy, units)
            self.assertEqual((actual.chosen_halls, actual.tied_plans), expected)
            checked += 1
        self.assertEqual(checked, 2500)

    def test_large_ranked_import_plans_quickly(self):
        halls = {f"H{i:03d}": {"C": 1, "R": 1} for i in range(200)}
        units = {**{f"J{i}": "C" for i in range(100)}, **{f"R{i}": "R" for i in range(200)}}
        started = time.perf_counter()
        result = allocate(units, [], Requirements(halls), Policy(priority=tuple(halls)), units)
        self.assertLess(time.perf_counter() - started, 2)
        self.assertEqual(result.chosen_halls, tuple(sorted(halls))[:100])

    def test_unbounded_equal_priority_fails_cleanly(self):
        halls = {f"H{i:02d}": {"C": 1} for i in range(30)}
        units = {f"J{i}": "C" for i in range(15)}
        with self.assertRaises(PlanTooLarge) as caught:
            allocate(units, [], Requirements(halls), Policy(), units)
        self.assertEqual(caught.exception.code, "plan_too_large")


if __name__ == "__main__":
    unittest.main()

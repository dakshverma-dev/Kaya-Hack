"""Decision-core tests: the eight scene->decision cases in docs/EVALUATION.md (prompts-and-docs branch).

Run with:  python -m unittest discover -s tests
No third-party packages required.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kitproof.models import (  # noqa: E402
    Observation,
    StockEvent,
    Reservation,
    Requirements,
    Policy,
    UNREADABLE,
    ISSUED,
)
from kitproof.eligibility import (  # noqa: E402
    resolve_eligibility,
    CONTENTS_UNVERIFIED,
    DISPUTED_LOCATION,
    ISSUED_OUT,
)
from kitproof.allocation import allocate  # noqa: E402


REQ = Requirements(per_hall={"A": 2, "B": 1})   # A needs two kits, B needs one
POL = Policy(priority=("A", "B"))               # A has the earlier shift


def accepted(unit, station, t, src=None):
    """A legible, contents-accepted sighting of a physical unit at a station."""
    return Observation(
        event_id=f"ev-{unit}-{station}-{t}",
        station=station,
        image_hash=f"hash-{unit}-{station}-{t}",
        time=t,
        unit_id=unit,
        contents_accepted=True,
        source=src or f"photo:{station}#label/{unit}",
    )


def decide(observations, events=(), reservations=(), req=REQ, pol=POL):
    elig = resolve_eligibility(observations, events)
    alloc = allocate(elig.eligible_unit_ids, reservations, req, pol)
    return elig, alloc


class TestDecisionCases(unittest.TestCase):

    def test_case1_slip_says_three_no_unit_verified(self):
        # A signed slip alone never makes stock eligible.
        elig, alloc = decide(observations=[])
        self.assertEqual(elig.eligible_unit_ids, frozenset())
        self.assertEqual(alloc.chosen_halls, ())  # neither hall can be promised

    def test_case2_two_photos_of_j17_dedup_to_B_only(self):
        elig, alloc = decide([
            accepted("J17", "G1", 1, "photo:gate#label"),
            accepted("J17", "R1", 2, "photo:rack1#label"),
        ])
        self.assertEqual(elig.eligible_unit_ids, frozenset({"J17"}))  # one unit, not two
        self.assertEqual(alloc.chosen_halls, ("B",))
        # both photos remain as evidence; current location is the newest sighting
        self.assertEqual(elig.status("J17").location, "R1")
        self.assertEqual(len(elig.status("J17").evidence), 2)

    def test_case3_fresh_j18_makes_A_feasible_and_preferred(self):
        elig, alloc = decide([
            accepted("J17", "R1", 2),
            accepted("J18", "R2", 3),
        ])
        self.assertEqual(elig.eligible_unit_ids, frozenset({"J17", "J18"}))
        self.assertEqual(alloc.chosen_halls, ("A",))         # priority favours A
        self.assertIn("B", alloc.alternatives)                # B still individually feasible

    def test_case4_reservation_to_B_is_preserved(self):
        elig, alloc = decide(
            [accepted("J17", "R1", 2), accepted("J18", "R2", 3)],
            reservations=[Reservation("J17", "B", "ledger:resv#1")],
        )
        self.assertEqual(alloc.chosen_halls, ("B",))          # B preserved; A needs two, has one free
        self.assertEqual(alloc.assignments["B"], ("J17",))

    def test_case5_all_three_verified_stages_both_no_reuse(self):
        elig, alloc = decide([
            accepted("J17", "R1", 2),
            accepted("J18", "R2", 3),
            accepted("J19", "R3", 4),
        ])
        self.assertEqual(set(alloc.chosen_halls), {"A", "B"})
        used = [u for units in alloc.assignments.values() for u in units]
        self.assertEqual(len(used), len(set(used)))           # no physical unit reused
        self.assertEqual(len(used), 3)

    def test_case6_unreadable_and_unverified_contents_request_checks_no_increment(self):
        covered = Observation(                                # covered digit -> unreadable
            event_id="ev-cov", station="R2", image_hash="h", time=1,
            unit_id=None, evidence_quality=UNREADABLE, source="photo:rack2#blur",
        )
        sealed = Observation(                                 # sealed carton, contents not accepted
            event_id="ev-seal", station="R2", image_hash="h2", time=2,
            unit_id="J20", contents_accepted=False, source="photo:rack2#J20",
        )
        elig, alloc = decide([covered, sealed])
        self.assertNotIn("J20", elig.eligible_unit_ids)        # no silent match
        self.assertEqual(alloc.chosen_halls, ())               # no stock increment
        self.assertTrue(len(elig.requested_checks) >= 2)       # a specific check for each
        self.assertEqual(elig.status("J20").reason, CONTENTS_UNVERIFIED)

    def test_case7a_equal_time_conflicting_locations_disputed(self):
        elig, _ = decide([
            accepted("J21", "R1", 5),
            accepted("J21", "R2", 5),   # same time, two racks -> disputed
        ])
        self.assertNotIn("J21", elig.eligible_unit_ids)
        self.assertEqual(elig.status("J21").reason, DISPUTED_LOCATION)

    def test_case7b_newer_issue_removes_unit(self):
        elig, _ = decide(
            [accepted("J22", "R1", 1)],
            events=[StockEvent(ISSUED, "J22", time=2, source="ledger:issue#9")],
        )
        self.assertNotIn("J22", elig.eligible_unit_ids)
        self.assertEqual(elig.status("J22").reason, ISSUED_OUT)

    def test_case7c_stale_replay_cannot_move_or_revive(self):
        # Late older photo does not move the box backward; current location stays newest.
        elig, _ = decide([
            accepted("J23", "R2", 3),
            accepted("J23", "G1", 1),   # replayed older sighting, lower time
        ])
        self.assertIn("J23", elig.eligible_unit_ids)
        self.assertEqual(elig.status("J23").location, "R2")

        # Replay of an older observation cannot reverse a newer issue.
        elig2, _ = decide(
            [accepted("J24", "R1", 1)],
            events=[StockEvent(ISSUED, "J24", time=2)],
        )
        self.assertNotIn("J24", elig2.eligible_unit_ids)

    def test_case8_recompute_on_priority_and_bom_change(self):
        obs = [accepted("J17", "R1", 2), accepted("J18", "R2", 3)]

        # Swap priority: B now wins the single-hall tie.
        _, alloc_swap = decide(obs, pol=Policy(priority=("B", "A")))
        self.assertEqual(alloc_swap.chosen_halls, ("B",))

        # Revise the BOM so A needs one: both halls now stageable together.
        _, alloc_bom = decide(obs, req=Requirements(per_hall={"A": 1, "B": 1}))
        self.assertEqual(set(alloc_bom.chosen_halls), {"A", "B"})


if __name__ == "__main__":
    unittest.main(verbosity=2)

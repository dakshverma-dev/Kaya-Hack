"""Systems the scoring tool can run, including the baselines KitProof is compared with.

Every system takes a scene snapshot (the JSON format used by kitproof/tools.py)
and returns a result shaped like `assess_staging` output, so one scorer handles
them all.

  kitproof     the real decision path (kitproof.tools.assess_staging)
  slip_count   Baseline 2: trusts the delivery slip's count, respects existing
               reservations and uses the same priority policy. It never asks
               for a check and cites no photo evidence.

Baseline 1 is single_prompt: one call to an installed local vision-capable model.
The public scenes carry typed observations, so its measured run is decision-level.
It uses no KitProof decision code and never receives an expected answer.
"""

from __future__ import annotations

from .allocation import allocate
from .tools import assess_staging, parse_inputs
from .model_baseline import single_prompt


def slip_count(payload: dict) -> dict:
    """Allocate as if every unit on the signed slip were physically available."""
    _, _, reservations, req, policy = parse_inputs(payload)
    slip = payload.get("slip") or {}
    count = int(slip.get("count", 0))
    reserved_ids = [r.unit_id for r in reservations]
    generic = [f"slip-unit-{i + 1}" for i in range(max(0, count - len(reserved_ids)))]
    alloc = allocate(set(reserved_ids) | set(generic), reservations, req, policy)
    return {
        "proposal": {
            "promised_halls": list(alloc.chosen_halls),
            "assignments": {h: list(u) for h, u in alloc.assignments.items()},
        },
        "halls": {h: {} for h in req.per_hall},
        "human_review_required": False,
        "review_requests": [],
        "findings": [],
        "next_useful_check": None,
    }


SYSTEMS = {
    "kitproof": assess_staging,
    "slip_count": slip_count,
    "single_prompt": single_prompt,
}

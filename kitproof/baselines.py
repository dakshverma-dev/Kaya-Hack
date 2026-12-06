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
    slip = payload.get("slip")
    if slip is None:
        slip = {}
    if isinstance(slip, dict):
        # Keep the original count-only comparator reproducible for archived runs.
        count = int(slip.get("count", 0))
        reserved_ids = [r.unit_id for r in reservations]
        generic = [f"slip-unit-{i + 1}" for i in range(max(0, count - len(reserved_ids)))]
        alloc = allocate(set(reserved_ids) | set(generic), reservations, req, policy)
    else:
        # CSV slips claim specific material lines. They remain claims: no photo
        # findings or acceptance evidence are manufactured by this comparator.
        items = {}
        for index, row in enumerate(slip):
            item = row.get("item_id")
            if not item:
                raise ValueError("Slip baseline needs an item_id on each CSV line")
            quantity = int(row.get("quantity", 1))
            if quantity < 1:
                raise ValueError("Slip quantities must be positive")
            unit = row.get("unit_id") or f"slip-line-{index + 1}"
            if unit in items and items[unit] != item:
                raise ValueError(f"Conflicting slip items for {unit}")
            items[unit] = item
            for extra in range(1, quantity):
                items[f"slip-line-{index + 1}-extra-{extra}"] = item
        alloc = allocate(set(items), reservations, req, policy, items)
    return {
        "proposal": {
            "promised_halls": list(alloc.chosen_halls),
            "assignments": {h: list(u) for h, u in alloc.assignments.items()},
        },
        "halls": {h: {} for h in req.per_hall},
        "human_review_required": alloc.human_tie,
        "review_requests": [],
        "findings": [],
        "next_useful_check": None,
    }


SYSTEMS = {
    "kitproof": assess_staging,
    "slip_count": slip_count,
    "single_prompt": single_prompt,
}

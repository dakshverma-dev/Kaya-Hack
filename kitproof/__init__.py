"""KitProof decision core.

Turns evidence (object photos, accepted-item tally, reservations) and a project
policy (required units per hall, shift priority) into an honest staging decision:
which halls can be promised a *complete* material kit, with a source for every
finding and an explicit handoff when the evidence is not good enough.

Pure standard library. No OCR, no MCP, no network here -- those layers wrap this
core. See docs/ENGINEERING.md (prompts-and-docs branch) for the contract this implements.
"""

from .models import Observation, StockEvent, Reservation, Requirements, Policy
from .eligibility import resolve_eligibility, EligibilityResult, UnitStatus
from .allocation import allocate, Allocation

__all__ = [
    "Observation",
    "StockEvent",
    "Reservation",
    "Requirements",
    "Policy",
    "resolve_eligibility",
    "EligibilityResult",
    "UnitStatus",
    "allocate",
    "Allocation",
]

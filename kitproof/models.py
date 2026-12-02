"""Typed records for the KitProof decision core.

These mirror the record tables in docs/ENGINEERING.md (prompts-and-docs branch), trimmed to the fields the
Round-1 decision actually consumes. Times are integer ticks (monotonic within a
project) so ordering is unambiguous in tests and replay; a real deployment can
substitute timezone-aware timestamps as long as they compare correctly.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional


# --- Evidence quality for a single sighting -------------------------------------------------

LEGIBLE = "legible"          # unit label readable and resolved
UNREADABLE = "unreadable"    # label present but cannot be read (covered digit, blur)
AMBIGUOUS = "ambiguous"      # resolves to more than one candidate unit

EVIDENCE_QUALITIES = frozenset({LEGIBLE, UNREADABLE, AMBIGUOUS})


@dataclass(frozen=True)
class Observation:
    """One object-only photo sighting of a unit at a station.

    ``unit_id`` is the resolved physical unit when the label is legible, else None.
    ``contents_accepted`` is True only when an accepted-item tally corroborates the
    unit's contents and quantity -- a signed slip alone never sets this True.
    """

    event_id: str
    station: str
    image_hash: str
    time: int
    unit_id: Optional[str] = None
    evidence_quality: str = LEGIBLE
    contents_accepted: bool = False
    source: str = ""  # resolves to the crop/row behind this sighting
    item_id: str = "C"
    acceptance_sources: tuple = field(default_factory=tuple)

    def __post_init__(self) -> None:
        if self.evidence_quality not in EVIDENCE_QUALITIES:
            raise ValueError(f"unknown evidence_quality: {self.evidence_quality!r}")
        if self.unit_id is not None and (not isinstance(self.unit_id, str) or not self.unit_id.strip()):
            raise ValueError("A physical unit ID must be nonempty, or null when unreadable")
        if type(self.contents_accepted) is not bool:
            raise ValueError("contents_accepted must be a boolean")
        if type(self.time) is not int or self.time < 0:
            raise ValueError("Observation time must be a nonnegative integer tick")


# --- Stock events that can change a unit's standing -----------------------------------------

OBSERVED = "observed"
TRANSFERRED = "transferred"
RESERVED = "reserved"
ISSUED = "issued"
QUARANTINED = "quarantined"
RELEASED = "released"

STOCK_EVENT_TYPES = frozenset(
    {OBSERVED, TRANSFERRED, RESERVED, ISSUED, QUARANTINED, RELEASED}
)


@dataclass(frozen=True)
class StockEvent:
    """A replayable event about a physical unit. Newer valid events win over older ones."""

    type: str
    unit_id: str
    time: int
    hall: Optional[str] = None  # for RESERVED: the owning hall
    source: str = ""

    def __post_init__(self) -> None:
        if self.type not in STOCK_EVENT_TYPES:
            raise ValueError(f"unknown stock event type: {self.type!r}")
        if type(self.time) is not int or self.time < 0 or not self.unit_id:
            raise ValueError("Stock events need a physical unit and a nonnegative integer time")
        if self.type in (RESERVED, TRANSFERRED) and not self.hall:
            raise ValueError("Reserved/transferred events need a destination")


@dataclass(frozen=True)
class Reservation:
    """A confirmed reservation of a physical unit to a hall. Survives replanning."""

    unit_id: str
    hall: str
    source: str = ""

    def __post_init__(self):
        if not self.unit_id or not self.hall:
            raise ValueError("Reservations need a physical unit and an owning hall")


# --- Project policy --------------------------------------------------------------------------

@dataclass(frozen=True)
class Requirements:
    """Required count of the package unit per hall (the BOM line under scope)."""

    per_hall: dict  # hall -> required integer count

    def halls(self) -> tuple:
        return tuple(self.per_hall.keys())

    def lines(self, hall: str) -> dict:
        value = self.per_hall[hall]
        return value if isinstance(value, dict) else {"C": value}

    def __post_init__(self):
        for hall in self.per_hall:
            if not isinstance(hall, str) or not hall.strip():
                raise ValueError("BOM halls must be nonempty strings")
            lines = self.lines(hall)
            if (not lines or any(not isinstance(item, str) or not item.strip() for item in lines)
                    or any(type(n) is not int or n <= 0 for n in lines.values())):
                raise ValueError("Each hall needs positive integer quantities for every BOM line")


@dataclass(frozen=True)
class Policy:
    """Documented shift priority: halls listed most-preferred first.

    Used only to break ties *after* maximising the number of complete halls.
    """

    priority: tuple = field(default_factory=tuple)
    groups: tuple = field(default_factory=tuple)

    def rank(self, hall: str) -> int:
        try:
            return self.priority.index(hall)
        except ValueError:
            return len(self.priority)  # unranked halls sort last

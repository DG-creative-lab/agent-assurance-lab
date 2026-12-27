"""Append-only records for offline use."""

from dataclasses import dataclass, field

from ..domain import Observation, Reference


@dataclass
class MemoryRecords:
    _rows: dict[Reference, Observation] = field(default_factory=dict)

    def find(self, reference: Reference) -> Observation | None:
        return self._rows.get(reference)

    def append(self, observation: Observation) -> Observation:
        return self._rows.setdefault(observation.reference, observation)

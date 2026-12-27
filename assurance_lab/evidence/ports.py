"""The evidence service needs a fresh, authorised project transaction per operation."""

from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol

from assurance_lab.contracts import PluginManifest, Project

from .domain import Observation, Reference


class Records(Protocol):
    def find(self, reference: Reference) -> Observation | None: ...

    def append(self, observation: Observation) -> Observation:
        """Insert once or return the original row under the same key, including on a race."""
        ...


@dataclass(frozen=True, slots=True)
class AuthorisedRecords:
    records: Records
    person_id: str
    method: PluginManifest | None  # Absent for historical reads.


class OpenRecords(Protocol):
    def __call__(
        self, project: Project, *, import_plugin: str | None
    ) -> AbstractContextManager[AuthorisedRecords]:
        """Authorise an import for this method, or a historical read when it is None."""
        ...

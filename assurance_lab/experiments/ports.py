"""Requirements of the offline experiment workflow."""

from collections.abc import Callable
from contextlib import AbstractContextManager
from dataclasses import dataclass
from typing import Protocol

from assurance_lab.contracts import EvidenceReference, Project

from .domain import Action, Attempt, Finding, Plan, Scenario, Study, StudyKey, Verdict


class Studies(Protocol):
    def create(self, plan: Plan) -> None: ...
    def load(self, key: StudyKey) -> Study | None: ...
    def add_attempt(self, key: StudyKey, attempt: Attempt) -> None: ...
    def add_finding(self, key: StudyKey, finding: Finding) -> None: ...


@dataclass(frozen=True, slots=True)
class StudyAccess:
    studies: Studies
    actor: str
    active_version: str | None
    read_source: Callable[[EvidenceReference, str], Scenario]
    recheck: Callable[[], None]


class OpenStudy(Protocol):
    def __call__(
        self, project: Project, key: StudyKey, action: Action
    ) -> AbstractContextManager[StudyAccess]:
        """Authorise and atomically commit a single offline operation."""
        ...


class Runner(Protocol):
    def __call__(self, scenario: Scenario) -> tuple[str, ...] | None: ...


class Evaluator(Protocol):
    def __call__(self, target: str, shortlist: tuple[str, ...]) -> Verdict: ...

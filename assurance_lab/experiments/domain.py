"""Immutable plans, attempts and assessments for the recorded-answer protocol."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from assurance_lab.contracts import EvidenceReference, Project

PROTOCOL = "recorded-shortlist/v1"


class Conflict(ValueError):
    """A frozen plan, attempt or finding cannot be replaced."""


class Action(Enum):
    PREPARE = "prepare"
    RUN = "run"
    READ = "read"


class Outcome(Enum):
    OBSERVED = "observed"
    MISSING = "missing"
    TIMEOUT = "timeout"


class Verdict(Enum):
    MATCH = "match"
    MISS = "miss"
    UNKNOWN = "unknown"


def _check_text(*values: str) -> None:
    if any(not isinstance(v, str) or not v.strip() or not v.isprintable() for v in values):
        raise ValueError("Expected non-empty printable text")


@dataclass(frozen=True, slots=True)
class StudyKey:
    project: Project
    plugin_id: str
    study_id: str

    def __post_init__(self) -> None:
        _check_text(self.plugin_id, self.study_id)


@dataclass(frozen=True, slots=True)
class Trial:
    trial_id: str
    source: EvidenceReference
    target: str

    def __post_init__(self) -> None:
        _check_text(self.trial_id, self.target)


@dataclass(frozen=True, slots=True)
class Plan:
    key: StudyKey
    plugin_version: str
    protocol: str
    evaluator: str
    trials: tuple[Trial, ...]
    created_by: str

    def __post_init__(self) -> None:
        _check_text(self.plugin_version, self.evaluator, self.created_by)
        if self.protocol != PROTOCOL:
            raise ValueError("Unsupported protocol")
        if not isinstance(self.trials, tuple) or not self.trials:
            raise ValueError("A frozen set of assignments is required")
        if len({t.trial_id for t in self.trials}) != len(self.trials):
            raise Conflict("Duplicate trial ID")
        if len({t.source.source_id for t in self.trials}) != len(self.trials):
            raise Conflict("One assignment per recorded case")
        for trial in self.trials:
            if (trial.source.project, trial.source.plugin_id) != (
                self.key.project,
                self.key.plugin_id,
            ):
                raise PermissionError("Evidence unavailable")

    def trial(self, trial_id: str) -> Trial:
        for trial in self.trials:
            if trial.trial_id == trial_id:
                return trial
        raise PermissionError("Trial unavailable")


@dataclass(frozen=True, slots=True)
class Scenario:
    """Only recorded input crosses the execution boundary. No target or score."""

    prompt: str
    answer: str
    shortlist: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Attempt:
    trial_id: str
    number: int
    outcome: Outcome
    actor: str
    at: datetime


@dataclass(frozen=True, slots=True)
class Finding:
    trial_id: str
    number: int
    evaluator: str
    verdict: Verdict
    actor: str
    at: datetime


@dataclass(frozen=True, slots=True)
class Summary:
    evaluator: str
    assigned: int
    attempts: int
    matches: int
    eligible: int

    @property
    def unknown(self) -> int:
        return self.assigned - self.eligible

    @property
    def rate(self) -> float | None:
        return self.matches / self.eligible if self.eligible else None


@dataclass(frozen=True, slots=True)
class Study:
    plan: Plan
    attempts: tuple[Attempt, ...] = ()
    findings: tuple[Finding, ...] = ()

    def next_number(self, trial_id: str) -> int:
        self.plan.trial(trial_id)
        history = [a for a in self.attempts if a.trial_id == trial_id]
        if any(a.outcome is Outcome.OBSERVED for a in history):
            raise Conflict("An observed trial is closed")
        return len(history) + 1

    def summary(self, evaluator: str) -> Summary:
        # At most one observed attempt per assignment. A missing retry never earns a vote.
        observed = {(a.trial_id, a.number) for a in self.attempts if a.outcome is Outcome.OBSERVED}
        decisions = {
            f.trial_id: f.verdict
            for f in self.findings
            if f.evaluator == evaluator and (f.trial_id, f.number) in observed
        }
        return Summary(
            evaluator,
            len(self.plan.trials),
            len(self.attempts),
            sum(v is Verdict.MATCH for v in decisions.values()),
            sum(v is not Verdict.UNKNOWN for v in decisions.values()),
        )

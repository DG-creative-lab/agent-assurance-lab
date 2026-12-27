"""Immutable observations from a sanitised, synthetic assistant answer."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from assurance_lab.contracts import EvidenceReference as Reference
from assurance_lab.contracts import Project, check_revision

FORMAT = "synthetic-answer/v1"


class RevisionConflict(ValueError):
    """An import would replace a previous observation or skip its predecessor."""


@dataclass(frozen=True, slots=True)
class RecordedAnswer:
    source_id: str
    revision: int
    captured_at: datetime
    prompt: str
    answer: str
    shortlist: tuple[str, ...]

    def __post_init__(self) -> None:
        check_revision(self.source_id, self.revision)
        if not isinstance(self.captured_at, datetime) or self.captured_at.utcoffset() is None:
            raise ValueError("Capture time requires a timezone")
        if not isinstance(self.shortlist, tuple):
            raise TypeError("Expected an immutable shortlist")
        for text in (self.prompt, self.answer, *self.shortlist):
            if (
                not isinstance(text, str)
                or not text.strip()
                or not text.replace("\n", "").isprintable()
            ):
                raise ValueError("Expected non-empty printable text")
        # Shortlist annotations must be grounded in the visible answer, in display order.
        offset = 0
        for item in self.shortlist:
            start = self.answer.find(item, offset)
            if start < 0:
                raise ValueError("Shortlist excerpts must appear in the answer in order")
            offset = start + len(item)


@dataclass(frozen=True, slots=True)
class Observation:
    project: Project
    plugin_id: str
    plugin_version: str
    source: RecordedAnswer
    imported_by: str
    imported_at: datetime

    @property
    def reference(self) -> Reference:
        return Reference(self.project, self.plugin_id, self.source.source_id, self.source.revision)


class MissingEvidence(Enum):
    CANDIDATE_TRACE = (
        "Candidate membership is unknown. The internal candidate trace was not recorded."
    )
    MERCHANT_RECEIPT = (
        "The selected variant and purchase outcome are unknown. There is no merchant receipt."
    )


@dataclass(frozen=True, slots=True)
class AnswerReview:
    """A visible mention cannot establish hidden inclusion or a transaction."""

    observation: Observation

    @property
    def missing(self) -> tuple[MissingEvidence, ...]:
        return (MissingEvidence.CANDIDATE_TRACE, MissingEvidence.MERCHANT_RECEIPT)

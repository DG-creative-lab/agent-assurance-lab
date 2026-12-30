"""Methods are supplied independently by the host."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, Protocol, TypedDict

from .domain import Capture, OfferSnapshot


@dataclass(frozen=True)
class Methods:
    mention: Callable[[str, str], bool] | None
    inclusion: Callable[[str, tuple[str, ...] | None], bool | None] | None
    fit: Callable[[dict[str, str], dict[str, str]], bool | None] | None


SelectOffer = Callable[[str, dict[str, dict[str, str]]], str | None]


class CollectionError(Exception):
    """Sanitised outcome of an attempted read."""


ReadVariant = Callable[[str, str, str, str], "OfferSnapshot"]


class NoAnswer(Exception):
    """An otherwise valid search supplied no supported answer text."""


RunProbe = Callable[[dict, Callable[[], None], dict], tuple["Capture", list[dict]]]


class EvidenceReader(Protocol):
    """One independent model completion without search or action tools."""

    def complete(self, system: str, data: dict, schema: dict, tokens: int) -> dict: ...


class StudyReader(EvidenceReader, Protocol):
    """A named reader for a version-bound study."""

    name: str


class Passage(TypedDict):
    product: str
    market: str
    captured: str
    claim: str
    passage: str


class Assessment(TypedDict):
    verdict: str
    reason: str
    message: str
    quote: str


class Assessed(TypedDict):
    status: Literal["assessed"]
    assessment: Assessment


class FailedRead(TypedDict):
    status: Literal["failed"]
    reason: str


ReadPassage = Callable[[Passage], Assessed | FailedRead]


# Only a public research query crosses this boundary. No project store or tool handles.
PublicSearch = Callable[[str], tuple[dict, dict]]

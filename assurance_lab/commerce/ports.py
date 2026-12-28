"""Methods are supplied independently by the host."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol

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


# Consumer-owned interface for a single independent read. No search or action tools.


class EvidenceReader(Protocol):
    name: str

    def complete(self, system: str, data: dict, schema: dict, tokens: int) -> dict: ...

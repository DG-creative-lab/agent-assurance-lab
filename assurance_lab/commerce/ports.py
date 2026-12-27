"""Methods are supplied independently by the host."""

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Methods:
    mention: Callable[[str, str], bool] | None
    inclusion: Callable[[str, tuple[str, ...] | None], bool | None] | None
    fit: Callable[[dict[str, str], dict[str, str]], bool | None] | None


SelectOffer = Callable[[str, dict[str, dict[str, str]]], str | None]

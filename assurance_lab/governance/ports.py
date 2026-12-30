"""Dependencies of a bounded reader study. No actor or project lookup is exposed."""

from collections.abc import Callable
from typing import Protocol


class Optimise(Protocol):
    def __call__(self, evaluate, train, validation, seed, reflect) -> dict: ...


Read = Callable[[str, dict], tuple[dict, dict]]
Reflect = Callable[[str], tuple[str, dict]]
Record = Callable[[str, dict], None]

# The owning module verifies the recording and replays each approved routing variant.
ReplayProfiles = Callable[[dict], dict]

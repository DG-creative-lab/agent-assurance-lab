"""The workspace supplies authority and work methods. The project owns persistence."""

from collections.abc import Callable, Iterable
from datetime import date
from typing import Protocol

from assurance_lab.contracts import Project


class ProjectStore(Protocol):
    def read(self, project: Project) -> dict: ...
    def commit(self, project: Project, state: dict, previous: int) -> None: ...


Authorize = Callable[[str], str]
RunMethod = Callable[[str, dict], dict]

Decide = Callable[[str, str], dict]
Search = Callable[[list[tuple[str, str, str, str, str]], str], list[dict]]


class FileSource(Protocol):
    def validation_history(self, project: Project) -> tuple[list[dict], list[dict]]: ...
    def file_snapshot(self, project: Project) -> tuple[int, int, Iterable[dict]]: ...


class ValidationStore(ProjectStore, FileSource, Protocol):
    pass


CheckClaim = Callable[[dict, int, Iterable[dict]], dict]


PlanCollection = Callable[[dict, list[dict], dict, str, str], dict]
Collect = Callable[[dict, dict], dict]

# The project selects immutable inputs. Only the isolated case reaches the reader.
PrepareReading = Callable[[dict, list[dict], dict, str], tuple[dict, dict]]
BindReading = Callable[[dict, dict, tuple | None], Callable[[], dict]]


BindInvestigation = Callable[[dict, dict, tuple | None], Callable[[Callable[[], None]], dict]]


class SourceMonitor(Protocol):
    def check(self, files: list, incoming: dict, captures: dict, bindings: list[dict]) -> dict: ...
    def eligible(self, files: list) -> set[str]: ...


# The host supplies only this project's investigation artefacts and immutable files.
CommercialIndex = Callable[[Project, list[dict], list[dict], date], dict]

# One current answer, earlier eligible cases and an optional corrected answer.
FormKnowledge = Callable[[dict, dict[str, dict], dict | None], dict]

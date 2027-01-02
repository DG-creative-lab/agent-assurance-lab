"""The workspace supplies authority and work methods. The project owns persistence."""

from collections.abc import Callable, Iterable
from datetime import date
from typing import Protocol

from assurance_lab.contracts import Project


class ProjectStore(Protocol):
    def read(self, project: Project) -> dict: ...
    def commit(
        self,
        project: Project,
        state: dict,
        previous: int,
        *,
        authorize: Callable[[], None] | None = None,
    ) -> None:
        """Check full capacity and receipt headroom before publishing against previous.

        Recheck supplied authority after acquiring the writer lock and immediately
        before publishing each body and the manifest. An exception cancels publication.
        Return generated revisions in state.
        """
        ...


class HistoryStore(ProjectStore, Protocol):
    def settings_history(self, project: Project) -> tuple[int, list[dict]]: ...
    def download(self, project: Project, revision: int, identity: str) -> dict: ...
    def legacy_preview(self, project: Project) -> dict: ...
    def upgrade(self, project: Project, baseline: str, authorize: Callable[[], None]) -> None: ...


class ApprovedReadStore(ProjectStore, Protocol):
    def discard_pending_read(
        self, project: Project, ledger: str, reservation: dict, usage: dict, elapsed_ms: int
    ) -> None:
        """Host-only accounting for a reserved read. Never return project data."""
        ...


class Authorize(Protocol):
    def __call__(self, permission: str, pinned_method: str | None = None) -> str:
        """Return the current actor after checking the operation and any stored method."""
        ...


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
# Each binding owns its meter so a stopped investigation can still report usage.
ReadUsage = Callable[[], dict]
BindReading = Callable[[dict, dict, tuple | None], tuple[Callable[[], dict], ReadUsage]]
BindInvestigation = Callable[
    [dict, dict, tuple | None], tuple[Callable[[Callable[[], None]], dict], ReadUsage]
]


class SourceMonitor(Protocol):
    def check(self, files: list, incoming: dict, captures: dict, bindings: list[dict]) -> dict: ...
    def eligible(self, files: list) -> set[str]: ...


# The host supplies only this project's investigation artefacts and immutable files.
CommercialIndex = Callable[[Project, list[dict], list[dict], date], dict]

# One current answer, earlier eligible cases and an optional corrected answer.
FormKnowledge = Callable[[dict, dict[str, dict], dict | None], dict]


class WorkspaceStore(HistoryStore, ValidationStore, ApprovedReadStore, Protocol):
    def summary(self, project: Project) -> dict: ...

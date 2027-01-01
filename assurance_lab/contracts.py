"""Shared, immutable descriptions. A manifest grants no execution rights."""

import re
from dataclasses import dataclass


class InvalidProviderCredentials(PermissionError):
    """A one-use key failed local validation before reservation or provider dispatch."""


@dataclass(frozen=True, slots=True)
class PluginManifest:
    plugin_id: str
    version: str
    name: str
    question: str

    def __post_init__(self) -> None:
        if not all(s.strip() for s in (self.plugin_id, self.version, self.name, self.question)):
            raise ValueError("Plugin metadata must be non-empty")


@dataclass(frozen=True, slots=True)
class Project:
    tenant_id: str
    project_id: str

    def require_valid(self) -> None:
        if any(
            not isinstance(value, str) or not value.strip() or "\x00" in value
            for value in (self.tenant_id, self.project_id)
        ):
            raise PermissionError("Project unavailable")


def check_revision(source_id: str, revision: int) -> None:
    if not isinstance(source_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", source_id):
        raise ValueError("Invalid source ID")
    if type(revision) is not int or not 1 <= revision <= 2147483647:
        raise ValueError("Expected a positive revision number")


@dataclass(frozen=True, slots=True)
class EvidenceReference:
    project: Project
    plugin_id: str
    source_id: str
    revision: int

    def __post_init__(self) -> None:
        check_revision(self.source_id, self.revision)
        if (
            not isinstance(self.plugin_id, str)
            or not self.plugin_id.strip()
            or "\x00" in self.plugin_id
        ):
            raise ValueError("Invalid plugin ID")

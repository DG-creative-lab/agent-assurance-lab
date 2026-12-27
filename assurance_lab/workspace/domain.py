"""Workspace authority and catalogue policy. No provider or product dependencies."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto

from assurance_lab.contracts import PluginManifest, Project


def _valid_identifier(value: str) -> bool:
    return isinstance(value, str) and bool(value.strip()) and "\x00" not in value


@dataclass(frozen=True, slots=True)
class VerifiedIdentity:
    """Claims supplied by a trusted session adapter, never by a project selector."""

    issuer: str
    subject: str
    expires_at: datetime

    def require_current(self, now: datetime) -> None:
        if (
            not _valid_identifier(self.issuer)
            or not _valid_identifier(self.subject)
            or not isinstance(self.expires_at, datetime)
            or self.expires_at.utcoffset() is None
            or self.expires_at <= now
        ):
            raise PermissionError("Authentication required")


class Role(Enum):
    ADMINISTRATOR = "administrator"
    ANALYST = "analyst"
    REVIEWER = "reviewer"


class Operation(Enum):
    LIST_PLUGINS = auto()
    VIEW_REPORT = auto()
    IMPORT_EVIDENCE = auto()
    VIEW_EVIDENCE = auto()
    PREPARE_STUDY = auto()
    REQUEST_OFFLINE_RUN = auto()
    RECORD_REVIEW = auto()
    MANAGE_MEMBERS = auto()
    CONFIGURE_PLUGINS = auto()
    AUTHORISE_SPEND = auto()
    AUTHORISE_EXTERNAL_CHANGE = auto()


_READ = {Operation.LIST_PLUGINS, Operation.VIEW_REPORT, Operation.VIEW_EVIDENCE}
_STUDY = {Operation.PREPARE_STUDY, Operation.REQUEST_OFFLINE_RUN, Operation.IMPORT_EVIDENCE}
_REVIEW = {Operation.RECORD_REVIEW}
_MANAGE = {Operation.MANAGE_MEMBERS, Operation.CONFIGURE_PLUGINS}
_PERMISSIONS = {
    Role.ADMINISTRATOR: _READ | _STUDY | _REVIEW | _MANAGE,
    Role.ANALYST: _READ | _STUDY,
    Role.REVIEWER: _READ | _REVIEW,
}


@dataclass(frozen=True, slots=True)
class Membership:
    tenant_id: str
    person_id: str
    role: Role
    revoked_at: datetime | None = None

    def allows(self, operation: Operation) -> bool:
        return self.revoked_at is None and operation in _PERMISSIONS.get(self.role, ())


@dataclass(frozen=True, slots=True)
class ProjectScope:
    """One observation of a person's membership and the project's configuration."""

    membership: Membership
    project: Project
    entitled: frozenset[str]
    enabled: frozenset[str]


def require_scope(
    requested: Project, scope: ProjectScope | None, operation: Operation
) -> ProjectScope:
    if (
        scope is None
        or scope.project != requested
        or scope.membership.tenant_id != requested.tenant_id
        or not scope.membership.allows(operation)
    ):
        raise PermissionError("Project unavailable")
    return scope


def available_plugins(
    installed: tuple[PluginManifest, ...], scope: ProjectScope
) -> tuple[PluginManifest, ...]:
    available = scope.entitled & scope.enabled
    return tuple(plugin for plugin in installed if plugin.plugin_id in available)

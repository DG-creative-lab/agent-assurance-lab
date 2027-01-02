"""Workspace authority and catalogue policy. No provider or product dependencies."""

import json
from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto
from hashlib import sha256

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
    MANAGE_PROJECT_SETTINGS = auto()
    AUTHORISE_SPEND = auto()
    AUTHORISE_EXTERNAL_CHANGE = auto()


_READ = {Operation.LIST_PLUGINS, Operation.VIEW_REPORT, Operation.VIEW_EVIDENCE}
_STUDY = {Operation.PREPARE_STUDY, Operation.REQUEST_OFFLINE_RUN, Operation.IMPORT_EVIDENCE}
_REVIEW = {Operation.RECORD_REVIEW}
_MANAGE = {Operation.MANAGE_MEMBERS, Operation.CONFIGURE_PLUGINS, Operation.MANAGE_PROJECT_SETTINGS}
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
    period_id: str | None = None

    def allows(self, operation: Operation) -> bool:
        return self.revoked_at is None and operation in _PERMISSIONS.get(self.role, ())


@dataclass(frozen=True, slots=True)
class ProjectScope:
    """One observation of a person's membership and the project's configuration."""

    membership: Membership
    project: Project
    entitled: frozenset[str]
    enabled: frozenset[str]

    def allows(self, operation: Operation) -> bool:
        return self.membership.allows(operation)


class PlatformGrant(Enum):
    READ = "read"
    RUN = "run"


class ExportGrant(Enum):
    FILE = "file"
    PROJECT = "project"


@dataclass(frozen=True, slots=True)
class VerifiedSession(VerifiedIdentity):
    """A verified active brand and public session generation, never a bearer credential."""

    tenant_id: str
    generation: str
    platform: frozenset[PlatformGrant] = frozenset()

    def require_brand(self, tenant: str, now: datetime) -> None:
        self.require_current(now)
        if (
            not _valid_identifier(self.generation)
            or not _valid_identifier(tenant)
            or tenant != self.tenant_id
        ):
            raise PermissionError("Workspace unavailable")


@dataclass(frozen=True, slots=True)
class Assignment:
    project: Project
    person_id: str
    period_id: str
    role: Role
    revision: str
    revoked_at: datetime | None = None


@dataclass(frozen=True, slots=True)
class AssignedScope(ProjectScope):
    """The access adapter resolves the assignment and separately issued grants together."""

    assignment: Assignment
    exports: frozenset[ExportGrant] = frozenset()

    def allows(self, operation: Operation) -> bool:
        member, assignment = self.membership, self.assignment
        return (
            assignment.project == self.project
            and assignment.person_id == member.person_id
            and _valid_identifier(member.person_id)
            and _valid_identifier(assignment.period_id)
            and assignment.period_id == member.period_id
            and _valid_identifier(assignment.revision)
            and assignment.revoked_at is None
            and member.allows(operation)
            and operation in _PERMISSIONS.get(assignment.role, ())
        )

    def can_export(self, grant: ExportGrant) -> bool:
        return grant in self.exports and self.allows(Operation.PREPARE_STUDY)


@dataclass(frozen=True, slots=True)
class Authority:
    session: VerifiedSession
    scope: AssignedScope

    @property
    def context(self) -> str:
        """A stale-view detector only. The server still resolves current access every time."""
        actor, scope = self.session, self.scope
        facts = [
            actor.issuer,
            actor.subject,
            actor.generation,
            actor.expires_at.isoformat(),
            actor.tenant_id,
            scope.project.project_id,
            scope.membership.person_id,
            scope.membership.period_id,
            scope.membership.role.value,
            scope.assignment.revision,
            scope.assignment.role.value,
            sorted(scope.entitled),
            sorted(scope.enabled),
            sorted(g.value for g in actor.platform),
            sorted(g.value for g in scope.exports),
        ]
        return sha256(json.dumps(facts).encode()).hexdigest()


def require_scope(
    requested: Project, scope: ProjectScope | None, operation: Operation
) -> ProjectScope:
    if (
        scope is None
        or scope.project != requested
        or scope.membership.tenant_id != requested.tenant_id
        or not scope.allows(operation)
    ):
        raise PermissionError("Project unavailable")
    return scope


def available_plugins(
    installed: tuple[PluginManifest, ...], scope: ProjectScope
) -> tuple[PluginManifest, ...]:
    available = scope.entitled & scope.enabled
    return tuple(plugin for plugin in installed if plugin.plugin_id in available)


@dataclass(frozen=True, slots=True)
class QueuedValidation:
    """Server-owned offline work. Carries attribution and inputs, never session credentials."""

    project: Project
    person_id: str
    context: str
    revision: int
    claim: tuple[tuple[str, str], ...]

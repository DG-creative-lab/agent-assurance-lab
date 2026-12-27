"""Inbound application API for the workspace."""

from datetime import UTC, datetime

from assurance_lab.contracts import PluginManifest

from .domain import (
    Operation,
    Project,
    ProjectScope,
    VerifiedIdentity,
    available_plugins,
    require_scope,
)
from .ports import CurrentIdentity, ProjectAccess


def require_identity(identity: CurrentIdentity, project: Project) -> VerifiedIdentity:
    actor = identity()
    if not isinstance(actor, VerifiedIdentity):
        raise PermissionError("Authentication required")
    actor.require_current(datetime.now(UTC))
    project.require_valid()
    return actor


def authorise_evidence(
    project: Project,
    scope: ProjectScope | None,
    installed: tuple[PluginManifest, ...],
    import_plugin: str | None,
) -> tuple[str, PluginManifest | None]:
    """Only new imports require a currently available method. Reads retain their original version."""
    if import_plugin is None:
        current = require_scope(project, scope, Operation.VIEW_EVIDENCE)
        return current.membership.person_id, None
    current = require_scope(project, scope, Operation.IMPORT_EVIDENCE)
    for method in available_plugins(installed, current):
        if method.plugin_id == import_plugin:
            return current.membership.person_id, method
    raise PermissionError("Project unavailable")


class ListProjectPlugins:
    def __init__(
        self,
        identity: CurrentIdentity,
        access: ProjectAccess,
        installed: tuple[PluginManifest, ...],
    ) -> None:
        if len({item.plugin_id for item in installed}) != len(installed):
            raise ValueError("Duplicate plugin ID")
        self._identity = identity
        self._access = access
        self._installed = installed

    def __call__(self, project: Project) -> tuple[PluginManifest, ...]:
        identity = require_identity(self._identity, project)
        scope = self._access.resolve(identity.issuer, identity.subject, project)
        return available_plugins(
            self._installed, require_scope(project, scope, Operation.LIST_PLUGINS)
        )


def authorise_study(
    project: Project,
    scope: ProjectScope | None,
    installed: tuple[PluginManifest, ...],
    plugin_id: str,
    operation: Operation,
) -> tuple[str, str | None]:
    """Historical read and replay use saved versions. New work needs an active method."""
    current = require_scope(project, scope, operation)
    if not current.membership.allows(Operation.VIEW_EVIDENCE):
        raise PermissionError("Project unavailable")
    if operation is Operation.VIEW_REPORT:
        return current.membership.person_id, None
    for method in available_plugins(installed, current):
        if method.plugin_id == plugin_id:
            return current.membership.person_id, method.version
    raise PermissionError("Project unavailable")

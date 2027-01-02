"""Inbound application API for the workspace."""

from datetime import UTC, datetime

from assurance_lab.contracts import PluginManifest

from .domain import (
    AssignedScope,
    Authority,
    Operation,
    Project,
    ProjectScope,
    VerifiedIdentity,
    VerifiedSession,
    available_plugins,
    require_scope,
)
from .ports import AssignedAccess, CurrentIdentity, ProjectAccess


def require_identity(identity: CurrentIdentity, project: Project) -> VerifiedIdentity:
    """Pilot services cannot enforce a hosted assignment or session generation."""
    actor = identity()
    if not isinstance(actor, VerifiedIdentity) or isinstance(actor, VerifiedSession):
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
    if not current.allows(Operation.VIEW_EVIDENCE):
        raise PermissionError("Project unavailable")
    if operation is Operation.VIEW_REPORT:
        return current.membership.person_id, None
    for method in available_plugins(installed, current):
        if method.plugin_id == plugin_id:
            return current.membership.person_id, method.version
    raise PermissionError("Project unavailable")


class WorkspaceAccess:
    """Resolve a fresh, assigned actor for hosted navigation, work and delivery."""

    def __init__(self, identity: CurrentIdentity, access: AssignedAccess):
        if not callable(identity) or not all(
            callable(getattr(access, name, None)) for name in ("resolve", "assigned")
        ):
            raise ValueError("Hosted access requires a verified session and assignment resolver.")
        self.identity = identity
        self.access = access

    def session(self, tenant: str) -> VerifiedSession:
        session = self.identity()
        if not isinstance(session, VerifiedSession):
            raise PermissionError("Authentication required")
        session.require_brand(tenant, datetime.now(UTC))
        return session

    def resolve(
        self, project: Project, operation: Operation, *, context: str | None = None
    ) -> Authority:
        project.require_valid()
        session = self.session(project.tenant_id)
        scope = self.access.resolve(session.issuer, session.subject, project)
        if not isinstance(scope, AssignedScope):
            raise PermissionError("Project unavailable")
        require_scope(project, scope, operation)
        authority = Authority(session, scope)
        if (context is not None and authority.context != context) or session != self.session(
            project.tenant_id
        ):
            raise PermissionError("Project unavailable")
        return authority

    def directory(self, tenant: str, summary) -> dict:
        session = self.session(tenant)
        projects = self.access.assigned(session.issuer, session.subject, tenant)
        visible = []
        rows = []
        for project in projects:
            if project.tenant_id != tenant:
                raise PermissionError("Workspace unavailable")
            try:
                authority = self.resolve(project, Operation.LIST_PLUGINS)
            except PermissionError:
                continue
            if authority.session != session:
                raise PermissionError("Workspace unavailable")
            item = summary(project)
            if item["id"] != project.project_id:
                raise PermissionError("Project unavailable")
            rows.append(
                {
                    "id": project.project_id,
                    "name": item["name"],
                    "unavailable": item.get("unavailable", False),
                    "context": authority.context,
                }
            )
            visible.append(authority)
        for authority in visible:
            self.resolve(authority.scope.project, Operation.LIST_PLUGINS, context=authority.context)
        if session != self.session(tenant):
            raise PermissionError("Workspace unavailable")
        return {"tenant": tenant, "expires": session.expires_at.isoformat(), "projects": rows}

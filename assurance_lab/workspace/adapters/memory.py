"""Synthetic workspace data for the offline preview and contract tests."""

from dataclasses import dataclass, field

from ..domain import AssignedScope, Assignment, ExportGrant, Membership, Project, ProjectScope


@dataclass
class MemoryProjectAccess:
    people: dict[tuple[str, str], str] = field(default_factory=dict)
    memberships: list[Membership] = field(default_factory=list)
    projects: set[Project] = field(default_factory=set)
    entitlements: dict[str, frozenset[str]] = field(default_factory=dict)
    settings: dict[Project, frozenset[str]] = field(default_factory=dict)

    def resolve(self, issuer: str, subject: str, project: Project) -> ProjectScope | None:
        person = self.people.get((issuer, subject))
        if person is None or project not in self.projects:
            return None
        current = [
            m
            for m in self.memberships
            if m.person_id == person and m.tenant_id == project.tenant_id and m.revoked_at is None
        ]
        if len(current) != 1:
            return None
        return ProjectScope(
            current[0],
            project,
            self.entitlements.get(project.tenant_id, frozenset()),
            self.settings.get(project, frozenset()),
        )


@dataclass
class MemoryAssignedAccess(MemoryProjectAccess):
    """Offline double for the hosted port. A pilot membership alone grants nothing."""

    assignments: dict[tuple[Project, str], Assignment] = field(default_factory=dict)
    exports: dict[tuple[Project, str, str], frozenset[ExportGrant]] = field(default_factory=dict)

    def assigned(self, issuer: str, subject: str, tenant: str) -> tuple[Project, ...]:
        person = self.people.get((issuer, subject))
        active = [
            m
            for m in self.memberships
            if m.tenant_id == tenant and m.person_id == person and m.revoked_at is None
        ]
        if not person or len(active) != 1 or not active[0].period_id:
            raise PermissionError("Workspace unavailable")
        return tuple(
            p for (p, user) in self.assignments if p.tenant_id == tenant and user == person
        )

    def resolve(self, issuer: str, subject: str, project: Project) -> AssignedScope | None:
        current = super().resolve(issuer, subject, project)
        if current is None:
            return None
        member = current.membership
        assignment = self.assignments.get((project, member.person_id))
        if assignment is None:
            return None
        return AssignedScope(
            member,
            project,
            current.entitled,
            current.enabled,
            assignment,
            self.exports.get((project, member.person_id, assignment.revision), frozenset()),
        )

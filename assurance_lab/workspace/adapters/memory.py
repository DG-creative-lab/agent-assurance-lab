"""Synthetic workspace data for the offline preview and contract tests."""

from dataclasses import dataclass, field

from ..domain import Membership, Project, ProjectScope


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

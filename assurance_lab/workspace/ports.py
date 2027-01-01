"""Dependencies consumed by workspace application services."""

from typing import Protocol

from .domain import AssignedScope, Project, ProjectScope, VerifiedIdentity


class CurrentIdentity(Protocol):
    def __call__(self) -> VerifiedIdentity | None:
        """Read the verified human identity for this request, or None."""
        ...


class ProjectAccess(Protocol):
    def resolve(self, issuer: str, subject: str, project: Project) -> ProjectScope | None:
        """Resolve the person and current project facts together, without caching authority."""
        ...


class AssignedAccess(ProjectAccess, Protocol):
    """Resolve current membership, assignment, grants and method state in one observation."""

    def assigned(self, issuer: str, subject: str, tenant: str) -> tuple[Project, ...]:
        """Return assigned candidates for an active membership. Deny missing membership."""
        ...

    def resolve(self, issuer: str, subject: str, project: Project) -> AssignedScope | None: ...

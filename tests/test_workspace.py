"""The catalogue contract is shared by the offline and PostgreSQL suites."""

import unittest
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from unittest.mock import Mock

from assurance_lab.bootstrap import preview_catalogue
from assurance_lab.contracts import PluginManifest
from assurance_lab.workspace.adapters.memory import MemoryProjectAccess
from assurance_lab.workspace.application import ListProjectPlugins
from assurance_lab.workspace.domain import (
    Membership,
    Operation,
    Project,
    ProjectScope,
    Role,
    VerifiedIdentity,
)

NORTH = Project("north", "pilot")
SOUTH = Project("south", "pilot")
EMPTY = Project("south", "empty")
PEOPLE = {("example", "avery"): "p1", ("example", "blair"): "p2", ("other", "avery"): "p3"}
MEMBERSHIPS = [
    Membership("north", "p1", Role.ANALYST),
    Membership("south", "p1", Role.REVIEWER),
    Membership("north", "p2", Role.ADMINISTRATOR),
]
PROJECTS = {NORTH, SOUTH, EMPTY}
ENTITLEMENTS = {"north": {"one", "two", "uninstalled"}, "south": {"two"}}
SETTINGS = {NORTH: {"one", "two", "uninstalled"}, SOUTH: {"one", "two"}}
ONE = PluginManifest("one", "1", "Example", "What was observed?")
TWO = PluginManifest("two", "1", "Another", "What changed?")


def session(subject="avery", issuer="example"):
    return VerifiedIdentity(issuer, subject, datetime.now(UTC) + timedelta(minutes=5))


class CatalogueContract:
    def setUp(self):
        self.identity = session()
        self.access = self.seed()
        self.catalogue = ListProjectPlugins(lambda: self.identity, self.access, (TWO, ONE))

    def test_switching_tenants_changes_role_and_catalogue(self):
        for project, role, expected in (
            (NORTH, Role.ANALYST, (TWO, ONE)),
            (SOUTH, Role.REVIEWER, (TWO,)),
            (NORTH, Role.ANALYST, (TWO, ONE)),
        ):
            with self.subTest(project=project):
                scope = self.access.resolve("example", "avery", project)
                self.assertEqual(scope.membership, Membership(project.tenant_id, "p1", role))
                self.assertEqual(self.catalogue(project), expected)

    def test_unknown_identity_or_scope_and_foreign_project_are_indistinguishable(self):
        for identity, project in (
            (session("unknown"), NORTH),
            (session(issuer="other"), NORTH),
            (session(issuer="unknown"), NORTH),
            (session(), Project("", "pilot")),
            (session(), Project("north", "pilot\x00")),
            (session(), Project("unknown", "pilot")),
            (session(), Project("north", "unknown")),
            (session(), Project("north", "empty")),
            (session("blair"), SOUTH),  # North administrator gets no South authority.
        ):
            self.identity = identity
            with (
                self.subTest(project=project, identity=identity),
                self.assertRaisesRegex(PermissionError, "^Project unavailable$"),
            ):
                self.catalogue(project)
        self.identity = session()
        self.assertEqual(self.catalogue(EMPTY), ())

    def test_revoke_then_rejoin_preserves_other_members_and_clients(self):
        self.assertEqual(self.catalogue(NORTH), (TWO, ONE))
        self.revoke_north()
        with self.assertRaisesRegex(PermissionError, "^Project unavailable$"):
            self.catalogue(NORTH)
        self.assertEqual(self.catalogue(SOUTH), (TWO,))
        self.identity = session("blair")
        self.assertEqual(self.catalogue(NORTH), (TWO, ONE))
        self.rejoin_north()
        self.identity = session()
        self.assertEqual(self.catalogue(NORTH), (TWO, ONE))
        scope = self.access.resolve("example", "avery", NORTH)
        self.assertEqual(scope.membership.role, Role.REVIEWER)

    def test_disabling_and_removing_entitlement_take_effect_on_next_read(self):
        self.assertEqual(self.catalogue(NORTH), (TWO, ONE))
        self.disable_north_two()
        self.assertEqual(self.catalogue(NORTH), (ONE,))
        self.assertEqual(self.catalogue(SOUTH), (TWO,))
        self.remove_north_one_entitlement()
        self.assertEqual(self.catalogue(NORTH), ())


class MemoryCatalogueTests(CatalogueContract, unittest.TestCase):
    def seed(self):
        return MemoryProjectAccess(
            PEOPLE.copy(),
            MEMBERSHIPS.copy(),
            PROJECTS.copy(),
            {k: frozenset(v) for k, v in ENTITLEMENTS.items()},
            {k: frozenset(v) for k, v in SETTINGS.items()},
        )

    def revoke_north(self):
        self.access.memberships[0] = replace(MEMBERSHIPS[0], revoked_at=datetime.now(UTC))

    def rejoin_north(self):
        self.access.memberships.append(Membership("north", "p1", Role.REVIEWER))

    def disable_north_two(self):
        self.access.settings[NORTH] -= {"two"}

    def remove_north_one_entitlement(self):
        self.access.entitlements["north"] -= {"one"}


class CatalogueTests(unittest.TestCase):
    def test_preview_uses_separate_project_settings(self):
        catalogue = preview_catalogue()
        self.assertEqual([p.plugin_id for p in catalogue(NORTH)], ["ai_visibility"])
        self.assertEqual([p.plugin_id for p in catalogue(SOUTH)], ["recommendation_fit"])

    def test_session_is_required_and_rechecked_before_lookup(self):
        access = Mock()
        identity = session()
        catalogue = ListProjectPlugins(lambda: identity, access, ())
        for identity in (
            None,
            "avery",
            replace(session(), expires_at=None),
            replace(session(), expires_at=datetime.now(UTC)),
            replace(session(), expires_at=datetime.now(UTC).replace(tzinfo=None)),
            session(" "),
            session(issuer=""),
        ):
            with (
                self.subTest(identity=identity),
                self.assertRaisesRegex(PermissionError, "Authentication required"),
            ):
                catalogue(NORTH)
        access.resolve.assert_not_called()

    def test_inconsistent_or_revoked_snapshot_is_denied(self):
        access = Mock()
        catalogue = ListProjectPlugins(session, access, (ONE,))
        for membership, project in (
            (MEMBERSHIPS[0], SOUTH),
            (MEMBERSHIPS[1], NORTH),
            (replace(MEMBERSHIPS[0], revoked_at=datetime.now(UTC)), NORTH),
            (MEMBERSHIPS[0], Project("north", "other")),
        ):
            access.resolve.return_value = ProjectScope(
                membership, project, frozenset({"one"}), frozenset({"one"})
            )
            with self.assertRaises(PermissionError):
                catalogue(NORTH)

    def test_duplicate_registration_is_rejected(self):
        with self.assertRaises(ValueError):
            ListProjectPlugins(session, MemoryProjectAccess(), (ONE, replace(ONE, version="2")))

    def test_role_policy_and_revocation(self):
        admin, analyst, reviewer = Role.ADMINISTRATOR, Role.ANALYST, Role.REVIEWER
        allowed = {
            Operation.LIST_PLUGINS: {admin, analyst, reviewer},
            Operation.VIEW_REPORT: {admin, analyst, reviewer},
            Operation.IMPORT_EVIDENCE: {admin, analyst},
            Operation.VIEW_EVIDENCE: {admin, analyst, reviewer},
            Operation.PREPARE_STUDY: {admin, analyst},
            Operation.REQUEST_OFFLINE_RUN: {admin, analyst},
            Operation.RECORD_REVIEW: {admin, reviewer},
            Operation.MANAGE_MEMBERS: {admin},
            Operation.CONFIGURE_PLUGINS: {admin},
            Operation.MANAGE_PROJECT_SETTINGS: {admin},
            Operation.AUTHORISE_SPEND: set(),
            Operation.AUTHORISE_EXTERNAL_CHANGE: set(),
        }
        for role in Role:
            member = Membership("north", "p1", role)
            revoked = replace(member, revoked_at=datetime.now(UTC))
            for operation in Operation:
                with self.subTest(role=role, operation=operation):
                    self.assertEqual(member.allows(operation), role in allowed[operation])
                    self.assertFalse(revoked.allows(operation))

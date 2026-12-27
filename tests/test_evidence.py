"""Run the same evidence behaviours in memory and on a restricted PostgreSQL pool."""

import json
import unittest
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime
from importlib.resources import files

from assurance_lab.bootstrap import memory_evidence, preview_evidence
from assurance_lab.evidence.adapters.recording import parse_recording
from assurance_lab.evidence.domain import MissingEvidence, RevisionConflict
from assurance_lab.workspace.adapters.memory import MemoryProjectAccess
from assurance_lab.workspace.domain import Membership, Project, Role
from tests.test_workspace import NORTH, SOUTH, session

METHOD = "ai_visibility"
OTHER = Project("north", "other")
FIXTURE = (
    files("assurance_lab.evidence.adapters").joinpath("decaf.json").read_text(encoding="utf-8")
)


class RecordingTests(unittest.TestCase):
    def test_visible_shortlist_and_limits(self):
        text = preview_evidence()
        self.assertIn("1. Harbour Decaf, 20 pods", text)
        self.assertIn("2. Orchard Decaf, 10 pods", text)
        self.assertIn("Candidate membership is unknown", text)
        self.assertIn("purchase outcome are unknown", text)
        self.assertIn("Synthetic answer", text)

    def test_preview_imports_supplied_revisions_and_displays_each_once(self):
        correction = json.dumps(json.loads(FIXTURE) | {"revision": 2, "prompt": "Corrected prompt"})
        text = preview_evidence(FIXTURE, correction, FIXTURE)
        self.assertEqual(text.count("Synthetic answer"), 2)
        self.assertIn("revision 1", text)
        self.assertIn("revision 2", text)
        self.assertIn("Corrected prompt", text)

    def test_reject_unsubstantiated_fields_and_invalid_revisions(self):
        for change in (
            {"format": "verified-merchant/v1"},
            {"format": "synthetic-answer/v2"},
            {"tenant_id": "south"},
            {"imported_by": "p2"},
            {"candidate_membership": True},
            {"merchant_receipt": "verified"},
            {"captured_at": "2026-01-01T00:00:00"},
            {"revision": True},
            {"revision": 0},
            {"answer": ""},
            {"shortlist": ["Invisible entry"]},
            {"shortlist": ["Orchard Decaf", "Harbour Decaf"]},
            {"shortlist": "not an array"},
        ):
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse_recording(json.dumps(json.loads(FIXTURE) | change))
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            parse_recording(FIXTURE.replace('"revision": 1', '"revision": 1, "revision": 2'))

    def test_no_visible_entries_do_not_prove_absence(self):
        source = parse_recording(
            json.dumps(
                json.loads(FIXTURE) | {"shortlist": [], "answer": "Which machine do you have?"}
            )
        )
        self.assertEqual(source.shortlist, ())
        with self.assertRaises(FrozenInstanceError):
            source.answer = "Changed"


class EvidenceContract:
    def setUp(self):
        self.actor = session()
        self.source = parse_recording(FIXTURE)
        self.evidence = self.seed()

    def test_candidate_and_outcome_evidence_are_missing_even_when_shortlist_is_empty(self):
        for revision, entries in enumerate((self.source.shortlist, ()), 1):
            source = replace(self.source, revision=revision, shortlist=entries)
            ref = self.evidence.import_answer(NORTH, METHOD, source)
            review = self.evidence.review(NORTH, ref)
            self.assertEqual(review.observation.source.shortlist, entries)
            self.assertIn(MissingEvidence.CANDIDATE_TRACE, review.missing)
            self.assertIn(MissingEvidence.MERCHANT_RECEIPT, review.missing)

    def test_retry_keeps_original_and_correction_preserves_history(self):
        ref = self.evidence.import_answer(NORTH, METHOD, self.source)
        original = self.evidence.review(NORTH, ref)
        self.assertEqual(original.observation.imported_by, "p1")
        self.assertEqual(original.observation.plugin_version, "0.1.0")
        self.assertEqual(original.observation.source, self.source)
        self.actor = session("admin")
        self.assertEqual(self.evidence.import_answer(NORTH, METHOD, self.source), ref)
        changed = replace(self.source, prompt="Corrected prompt")
        with self.assertRaises(RevisionConflict):
            self.evidence.import_answer(NORTH, METHOD, changed)
        with self.assertRaises(RevisionConflict):
            self.evidence.import_answer(NORTH, METHOD, replace(changed, revision=3))
        correction = replace(changed, revision=2)
        new = self.evidence.import_answer(NORTH, METHOD, correction)
        self.assertEqual(self.evidence.review(NORTH, ref), original)
        saved = self.evidence.review(NORTH, new).observation
        self.assertEqual(saved.source, correction)
        self.assertEqual(saved.imported_by, "p3")

    def test_same_source_and_project_under_two_clients_and_another_project(self):
        north = self.evidence.import_answer(NORTH, METHOD, self.source)
        for project in (SOUTH, OTHER):
            with self.assertRaises(PermissionError):
                self.evidence.review(project, north)
            with self.assertRaises(PermissionError):
                self.evidence.review(project, replace(north, project=project))
            with self.assertRaises(RevisionConflict):
                self.evidence.import_answer(project, METHOD, replace(self.source, revision=2))
            local = replace(self.source, prompt="Another project")
            other = self.evidence.import_answer(project, METHOD, local)
            self.assertEqual(self.evidence.review(project, other).observation.source, local)
            self.assertEqual(self.evidence.review(NORTH, north).observation.source, self.source)

    def test_reviewer_can_read_but_cannot_import_or_select_foreign_project(self):
        ref = self.evidence.import_answer(NORTH, METHOD, self.source)
        south = self.evidence.import_answer(SOUTH, METHOD, self.source)
        self.actor = session("reviewer")
        self.assertEqual(self.evidence.review(NORTH, ref).observation.source, self.source)
        with self.assertRaises(PermissionError):
            self.evidence.import_answer(NORTH, METHOD, replace(self.source, revision=2))
        with self.assertRaises(PermissionError):
            self.evidence.import_answer(SOUTH, METHOD, self.source)
        with self.assertRaises(PermissionError):
            self.evidence.review(SOUTH, south)
        self.actor = None
        with self.assertRaises(PermissionError):
            self.evidence.review(NORTH, ref)
        with self.assertRaises(PermissionError):
            self.evidence.import_answer(NORTH, METHOD, self.source)

    def test_disabled_or_unentitled_method_blocks_import_but_history_survives(self):
        ref = self.evidence.import_answer(NORTH, METHOD, self.source)
        for unavailable in ("recommendation_fit", "uninstalled"):
            with self.assertRaises(PermissionError):
                self.evidence.import_answer(NORTH, unavailable, self.source)
            with self.assertRaises(PermissionError):
                self.evidence.review(NORTH, replace(ref, plugin_id=unavailable))
        self.disable()
        with self.assertRaises(PermissionError):
            self.evidence.import_answer(NORTH, METHOD, replace(self.source, revision=2))
        self.actor = session("reviewer")
        self.assertEqual(self.evidence.review(NORTH, ref).observation.source, self.source)

    def test_revocation_blocks_reads_and_writes_and_preserves_peer_history(self):
        ref = self.evidence.import_answer(NORTH, METHOD, self.source)
        self.revoke()
        with self.assertRaises(PermissionError):
            self.evidence.review(NORTH, ref)
        with self.assertRaises(PermissionError):
            self.evidence.import_answer(NORTH, METHOD, replace(self.source, revision=2))
        self.evidence.import_answer(SOUTH, METHOD, self.source)
        self.actor = session("reviewer")
        self.assertEqual(self.evidence.review(NORTH, ref).observation.source, self.source)


def example_workspace():
    methods = frozenset({METHOD, "uninstalled"})
    return MemoryProjectAccess(
        people={
            ("example", "avery"): "p1",
            ("example", "reviewer"): "p2",
            ("example", "admin"): "p3",
        },
        memberships=[
            Membership("north", "p1", Role.ANALYST),
            Membership("south", "p1", Role.ANALYST),
            Membership("north", "p2", Role.REVIEWER),
            Membership("north", "p3", Role.ADMINISTRATOR),
        ],
        projects={NORTH, SOUTH, OTHER},
        entitlements={"north": methods, "south": methods},
        settings={p: methods | {"recommendation_fit"} for p in (NORTH, SOUTH, OTHER)},
    )


class MemoryEvidenceTests(EvidenceContract, unittest.TestCase):
    def seed(self):
        self.access = example_workspace()
        return memory_evidence(lambda: self.actor, self.access)

    def disable(self):
        self.access.settings[NORTH] = frozenset()

    def revoke(self):
        members = self.access.memberships
        members[0] = replace(members[0], revoked_at=datetime.now(UTC))

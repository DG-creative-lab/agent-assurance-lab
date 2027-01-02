"""Exercise the same hosted policy through the access port and actual offline request handlers."""

import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from unittest.mock import patch

from assurance_lab.bootstrap import FIT, VISIBILITY, commerce_dispatch, hosted_dispatch
from assurance_lab.projects.adapters import directory
from assurance_lab.projects.adapters.directory import Directory
from assurance_lab.projects.application import create
from assurance_lab.workspace.adapters.memory import MemoryAssignedAccess, MemoryProjectAccess
from assurance_lab.workspace.domain import (
    Assignment,
    ExportGrant,
    Membership,
    Operation,
    PlatformGrant,
    Project,
    Role,
    VerifiedIdentity,
    VerifiedSession,
)
from tests.test_commerce import manual
from tests.test_evidence_quality import CLAIM as CITED
from tests.test_evidence_quality import LINK, SOURCE
from tests.test_probes import overview
from tests.test_shopper_outcomes import observation
from tests.test_validation import CLAIM, NOTE

NORTH = Project("north", "pilot")
SOUTH = Project("south", "pilot")
HIDDEN = Project("north", "launch")
ADMIN = Role.ADMINISTRATOR
USER = Role.ANALYST
REVIEWER = Role.REVIEWER
METHODS = frozenset({VISIBILITY.plugin_id, FIT.plugin_id})


class HostedTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.store = Directory(self.root)
        self.session = VerifiedSession(
            "trusted", "subject", datetime.now(UTC) + timedelta(hours=1), "north", "first"
        )
        self.access = MemoryAssignedAccess(
            people={("trusted", "subject"): "avery"},
            projects={NORTH, SOUTH, HIDDEN},
            memberships=[
                Membership("north", "avery", ADMIN, period_id="n1"),
                Membership("south", "avery", USER, period_id="s1"),
            ],
            assignments={
                (NORTH, "avery"): Assignment(NORTH, "avery", "n1", ADMIN, "a1"),
                (SOUTH, "avery"): Assignment(SOUTH, "avery", "s1", USER, "a2"),
            },
            entitlements={"north": METHODS, "south": METHODS},
            settings={NORTH: METHODS, SOUTH: METHODS, HIDDEN: METHODS},
        )
        for p in self.access.projects:
            create(self.store, p, p.tenant_id + " " + p.project_id, "Market: " + p.tenant_id)
        self.app = hosted_dispatch(
            identity=lambda: self.session, access=self.access, store=self.store
        )

    def listing(self, tenant="north"):
        return self.app(f"/api/t/{tenant}/projects", {})

    def prefix(self, tenant="north"):
        (item,) = self.listing(tenant)["projects"]
        return f"/api/t/{tenant}/p/pilot/{item['context']}/"

    def role(self, role, assigned):
        self.access.memberships[0] = replace(self.access.memberships[0], role=role)
        self.access.assignments[NORTH, "avery"] = replace(
            self.access.assignments[NORTH, "avery"], role=assigned
        )

    def test_unconfigured_and_pilot_dependencies_cannot_seed_hosted_access(self):
        empty = Directory(self.root / "unused")
        for identity, access, store in (
            (None, self.access, empty),
            (lambda: self.session, None, empty),
            (lambda: self.session, MemoryProjectAccess(), empty),
            (lambda: self.session, self.access, None),
        ):
            with self.assertRaises(ValueError):
                hosted_dispatch(identity=identity, access=access, store=store)
        self.assertFalse(empty.root.exists())
        pilot = commerce_dispatch(lambda: self.session, self.access, NORTH)
        with self.assertRaises(PermissionError):
            pilot("/api/start", {})
        with patch("assurance_lab.harness.adapters.live.development_key") as key:
            for path in (
                "/api/projects",
                "/api/new-project",
                "/api/chats/open",
                "/api/p/Commerce/open",
                "/api/connect/begin",
                self.prefix() + "live",
                self.prefix() + "approve-probe",
            ):
                with self.assertRaises(PermissionError):
                    self.app(path, {})
            with self.assertRaises(PermissionError):
                self.app(self.prefix() + "open", {}, credentials=("openai", "secret", None))
            key.assert_not_called()
        self.assertFalse((self.root / "local").exists())

    def test_identity_and_assignment_required_on_lists_and_direct_links(self):
        prefix = self.prefix()
        valid = self.session
        for invalid in (
            None,
            VerifiedIdentity(valid.issuer, valid.subject, valid.expires_at),
            replace(valid, issuer="other"),
            replace(valid, subject="unknown"),
            replace(valid, expires_at=datetime.now(UTC)),
            replace(valid, expires_at=datetime.now()),
            replace(valid, tenant_id="east"),
            replace(valid, generation=""),
        ):
            self.session = invalid
            with self.assertRaises(PermissionError):
                self.listing()
            with self.assertRaises(PermissionError):
                self.app(prefix + "open", {})
        self.session = valid
        with self.assertRaises(PermissionError):
            self.app(prefix.replace("/pilot/", "/launch/") + "open", {})
        for path in ("settings", "open", "catalogue", "lab-history", "validate", "download"):
            with self.assertRaises(PermissionError):
                self.app(prefix.replace("/north/", "/south/") + path, {"role": "administrator"})
        original = self.access.assignments[NORTH, "avery"]
        for changes in (
            {"revoked_at": datetime.now(UTC)},
            {"period_id": "previous"},
            {"project": SOUTH},
            {"person_id": "other"},
        ):
            self.access.assignments[NORTH, "avery"] = replace(original, **changes)
            self.assertEqual(self.listing()["projects"], [])
            with self.assertRaises(PermissionError):
                self.app(prefix + "open", {})
        self.access.assignments[NORTH, "avery"] = original
        self.access.memberships[0] = replace(
            self.access.memberships[0], revoked_at=datetime.now(UTC)
        )
        with self.assertRaises(PermissionError):
            self.listing()
        with self.assertRaises(PermissionError):
            self.app(prefix + "open", {})

    def test_same_operation_matrix_through_port_and_dispatch(self):
        self.app(self.prefix() + "upload", {"name": "offer.txt", "text": NOTE, "revision": 1})
        for tenant, assignment, admin, worker in (
            (ADMIN, ADMIN, True, True),
            (ADMIN, USER, False, True),
            (USER, ADMIN, False, True),
            (USER, USER, False, True),
            (REVIEWER, REVIEWER, False, False),
        ):
            self.role(tenant, assignment)
            prefix = self.prefix()
            cases = (
                (Operation.VIEW_EVIDENCE, "open", {}, True),
                (Operation.MANAGE_PROJECT_SETTINGS, "settings-history", {"revision": 2}, admin),
                (
                    Operation.REQUEST_OFFLINE_RUN,
                    "validate",
                    {"revision": 2, "claim": CLAIM},
                    worker,
                ),
            )
            for op, action, data, allowed in cases:
                with self.subTest(tenant=tenant, assignment=assignment, action=action):
                    if allowed:
                        self.app.workspace.resolve(NORTH, op)
                        self.assertTrue(self.app(prefix + action, data))
                    else:
                        with self.assertRaises(PermissionError):
                            self.app.workspace.resolve(NORTH, op)
                        with self.assertRaises(PermissionError):
                            self.app(prefix + action, data)
            if not admin:
                with self.assertRaises(PermissionError):
                    self.app(
                        prefix + "settings",
                        {"role": "administrator", "name": "Bad", "revision": 2, "instructions": ""},
                    )
            if not worker:
                with self.assertRaises(PermissionError):
                    self.app(prefix + "upload", {"name": "offer.txt", "text": NOTE, "revision": 2})
                self.assertEqual(self.app(prefix + "catalogue", {})["actions"], [])
                self.app.workspace.resolve(NORTH, Operation.RECORD_REVIEW)

    def test_switch_same_project_id_never_carries_settings_context_or_files(self):
        north = self.prefix()
        self.app(
            north + "settings",
            {"revision": 1, "name": "North team", "instructions": "Private North"},
        )
        doc = self.app(
            north + "upload", {"revision": 2, "name": "offer.txt", "text": "North terms"}
        )["state"]["files"][0]
        self.session = replace(self.session, tenant_id="south", generation="switch")
        south = self.prefix("south")
        with self.assertRaises(PermissionError):
            self.app(north + "open", {})
        with self.assertRaises(PermissionError):
            self.app(north.replace("north", "south") + "open", {})
        with self.assertRaises(PermissionError):
            self.app(
                south + "settings", {"revision": 1, "name": "South", "instructions": "Attempt"}
            )
        state = self.app(
            south + "upload", {"revision": 1, "name": "offer.txt", "text": "South terms"}
        )["state"]
        self.assertEqual([f["text"] for f in state["files"]], ["South terms"])
        self.assertNotIn("Private North", str(state))
        self.access.exports[SOUTH, "avery", "a2"] = frozenset({ExportGrant.FILE})
        with self.assertRaises(PermissionError):
            self.app(self.prefix("south") + "download", {"revision": 2, "file": doc["id"]})
        self.session = replace(self.session, tenant_id="north", generation="return")
        with self.assertRaises(PermissionError):
            self.app(north + "open", {})
        self.assertEqual(
            self.app(self.prefix() + "open", {})["state"]["instructions"], "Private North"
        )

    def test_catalogue_and_direct_platform_work_use_separate_current_grants(self):
        for grants in (frozenset(), frozenset({PlatformGrant.RUN})):
            self.session = replace(self.session, platform=grants)
            prefix = self.prefix()
            self.assertFalse(self.app(prefix + "catalogue", {})["platform"])
            for action in (
                "lab-release",
                "lab-recording",
                "study",
                "lab",
                "replay",
                "memory",
                "routes",
            ):
                with self.assertRaises(PermissionError):
                    self.app(prefix + action, {"study": "skills"})
        self.session = replace(self.session, platform=frozenset({PlatformGrant.READ}))
        prefix = self.prefix()
        self.assertTrue(self.app(prefix + "lab-release", {})["packaged"])
        self.assertFalse(
            any(row["operations"] for row in self.app(prefix + "catalogue", {})["studies"])
        )
        with self.assertRaises(PermissionError):
            self.app(prefix + "lab", {})
        self.session = replace(self.session, platform=frozenset(PlatformGrant))
        prefix = self.prefix()
        self.assertTrue(self.app(prefix + "lab", {}))
        with self.assertRaises(PermissionError):
            self.app(prefix + "memory", {"mode": "model"})

        def revoke(study):
            self.session = replace(self.session, platform=frozenset())
            return {"private": "withheld"}

        with (
            patch("assurance_lab.bootstrap.study_recording", side_effect=revoke),
            self.assertRaises(PermissionError),
        ):
            self.app(prefix + "lab-recording", {"study": "skills"})

    def test_recheck_before_sensitive_write_and_after_export(self):
        prefix = self.prefix()
        with self.assertRaises(PermissionError):
            self.app(prefix + "export", {"revision": 1})
        read = self.store.read

        def demote(project):
            data = read(project)
            self.role(USER, USER)
            return data

        with (
            patch.object(self.store, "read", side_effect=demote),
            self.assertRaises(PermissionError),
        ):
            self.app(prefix + "settings", {"revision": 1, "name": "Changed", "instructions": ""})
        self.assertEqual(read(NORTH)["revision"], 1)
        self.access.exports[NORTH, "avery", "a1"] = frozenset({ExportGrant.PROJECT})
        prefix = self.prefix()
        self.assertTrue(self.app(prefix + "export", {"revision": 1}))
        with self.assertRaises(PermissionError):
            self.app(prefix + "download", {"revision": 1, "file": "arbitrary"})

        def revoke(project):
            data = read(project)
            self.access.exports.clear()
            return data

        with (
            patch.object(self.store, "read", side_effect=revoke),
            self.assertRaises(PermissionError),
        ):
            self.app(prefix + "export", {"revision": 1})

    def test_queue_pins_actor_and_inputs_rechecks_dispatch_and_delivery(self):
        self.app(self.prefix() + "upload", {"revision": 1, "name": "offer.txt", "text": NOTE})
        context = self.listing()["projects"][0]["context"]
        payload = {"claim": dict(CLAIM), "revision": 2}
        job = self.app.queue_validation(NORTH, context, payload)
        self.assertEqual(job.person_id, "avery")
        payload["claim"]["product"] = "Changed"
        self.assertEqual(self.app.execute(job)["action"], "supported")
        with self.assertRaises(PermissionError):
            self.app.execute(replace(job, person_id="another"))
        self.role(USER, USER)
        with patch.object(self.store, "file_snapshot") as read, self.assertRaises(PermissionError):
            self.app.execute(job)
        read.assert_not_called()
        current = self.listing()["projects"][0]["context"]
        job = self.app.queue_validation(NORTH, current, {"claim": CLAIM, "revision": 2})

        def revoke(*args):
            self.access.entitlements["north"] = frozenset()
            return {"action": "supported", "missing": None, "checked": 0}

        with (
            patch("assurance_lab.commerce.domain.validation.validate", side_effect=revoke),
            self.assertRaises(PermissionError),
        ):
            self.app.execute(job)
        prefix = self.prefix()
        self.assertFalse(self.app(prefix + "open", {})["workspace"]["methods"])
        with self.assertRaises(PermissionError):
            self.app(prefix + "validate", {"claim": CLAIM, "revision": 2})

    def test_expiry_rejoin_and_grant_changes_cannot_resurrect_a_job(self):
        context = self.listing()["projects"][0]["context"]
        job = self.app.queue_validation(NORTH, context, {"claim": CLAIM, "revision": 1})
        session = self.session
        with patch.object(self.store, "file_snapshot") as read:
            for invalid in (
                None,
                replace(session, expires_at=datetime.now(UTC)),
                replace(session, tenant_id="south"),
                replace(session, generation="renewed"),
            ):
                self.session = invalid
                with self.assertRaises(PermissionError):
                    self.app.execute(job)
            self.session = session
            self.access.memberships[0] = replace(self.access.memberships[0], period_id="n2")
            self.assertEqual(self.listing()["projects"], [])
            self.access.assignments[NORTH, "avery"] = replace(
                self.access.assignments[NORTH, "avery"], period_id="n2", revision="new"
            )
            self.assertTrue(self.listing()["projects"])
            with self.assertRaises(PermissionError):
                self.app.execute(job)
            read.assert_not_called()

    def test_catalogue_actions_and_direct_writes_require_current_method(self):
        prefix = self.prefix()
        self.assertIn("write-knowledge", self.app(prefix + "catalogue", {})["actions"])
        self.assertTrue(self.app(prefix + "validation-memory", {"revision": 1}))
        with self.assertRaisesRegex(ValueError, "Unexpected knowledge"):
            self.app(prefix + "save-belief", {})
        self.access.settings[NORTH] = frozenset({FIT.plugin_id})
        limited = self.prefix()
        self.assertEqual(self.app(limited + "catalogue", {})["actions"], [])
        self.assertFalse(self.app(limited + "open", {})["workspace"]["access"]["upload"])
        for action in (
            "upload",
            "observe",
            "save-belief",
            "review-draft",
            "validation-memory",
            "acknowledge-source",
        ):
            for path in (prefix, limited):
                with self.assertRaises(PermissionError):
                    self.app(path + action, {})
        self.assertEqual(self.store.read(NORTH)["revision"], 1)

    def test_disabled_chat_method_preserves_history_and_allows_a_fresh_chat(self):
        self.role(USER, USER)
        fields = {
            "chat": None,
            "basis": None,
            "file": None,
            "entry": "question",
            "text": "Which blend fits?",
        }
        original = self.app(
            self.prefix() + "message", fields | {"revision": 1, "method": VISIBILITY.plugin_id}
        )
        self.access.settings[NORTH] = frozenset({FIT.plugin_id})
        prefix = self.prefix()
        saved = self.app(prefix + "open", {})
        self.assertTrue(saved["workspace"]["access"]["prepare"])
        self.assertEqual(saved["state"]["chats"], original["state"]["chats"])
        request = fields | {"revision": saved["state"]["revision"], "method": "auto"}
        with self.assertRaises(PermissionError):
            self.app(prefix + "message", request | {"chat": original["chat"]})
        fresh = self.app(prefix + "message", request)
        current, previous = fresh["state"]["chats"]
        self.assertEqual(current["plan"]["inputs"]["method"], FIT.plugin_id)
        self.assertEqual(previous, saved["state"]["chats"][0])

    @staticmethod
    def plan_request(chat, plan, revision):
        return {
            "revision": revision,
            "chat": chat,
            "inputs": plan["inputs"],
            "queries": [q["text"] for q in plan["scenarios"]],
            "catalogue": None,
            "variant": None,
        }

    def mixed_method_chat(self):
        prefix = self.prefix()
        first = self.app(
            prefix + "message",
            {
                "revision": self.store.read(NORTH)["revision"],
                "chat": None,
                "basis": None,
                "file": None,
                "entry": "question",
                "text": "Product: Harbour Select\nMarket: GB",
                "method": FIT.plugin_id,
            },
        )
        original = first["state"]["artefacts"][-1]
        fields = original["data"]["inputs"] | {"method": VISIBILITY.plugin_id}
        plan = self.app(prefix + "plan", {"fields": fields})
        second = self.app(
            prefix + "save-plan",
            self.plan_request(first["chat"], plan, first["state"]["revision"]),
        )
        return original, second["state"]["artefacts"][-1]

    def test_disabled_chat_cannot_be_reopened_by_saving_an_older_enabled_plan(self):
        self.role(USER, USER)
        older, current = self.mixed_method_chat()
        self.access.settings[NORTH] = frozenset({FIT.plugin_id})
        prefix = self.prefix()
        before = self.store.read(NORTH)
        self.assertEqual(before["chats"][0]["plan"]["inputs"]["method"], VISIBILITY.plugin_id)
        save = self.plan_request(older["chat"], older["data"], before["revision"])
        with self.assertRaises(PermissionError):
            self.app(prefix + "save-plan", save)
        self.assertEqual(self.store.read(NORTH), before)

        message = {
            "revision": before["revision"],
            "chat": None,
            "basis": current["id"],
            "file": None,
            "entry": "question",
            "text": "Which blend fits?",
            "method": "auto",
        }
        for method in ("auto", FIT.plugin_id):
            with self.subTest(method=method), self.assertRaises(PermissionError):
                self.app(prefix + "message", message | {"method": method})
        self.assertEqual(self.store.read(NORTH), before)
        fresh = self.app(prefix + "message", message | {"basis": older["id"]})
        new_chat, original = fresh["state"]["chats"]
        self.assertNotEqual(new_chat["id"], original["id"])
        self.assertEqual(new_chat["plan"]["inputs"]["product"], "Harbour Select")
        self.assertEqual(new_chat["plan"]["inputs"]["method"], FIT.plugin_id)
        self.assertEqual(original, before["chats"][0])

    def test_hosted_shopify_import_requires_fit_and_import_permission(self):
        self.role(USER, USER)
        self.access.settings[NORTH] = frozenset({VISIBILITY.plugin_id})
        prefix = self.prefix()
        access = self.app(prefix + "open", {})["workspace"]["access"]
        self.assertTrue(access["upload"])
        self.assertFalse(access["shopify"])
        fields = {"revision": 1, "chat": None, "parent": None}
        catalogue = {"example": "roastworks"}
        for action, payload in (
            ("observe", fields | {"observation": observation()}),
            ("product", catalogue),
            ("plan", {"fields": {}, "catalogue": catalogue}),
            (
                "save-plan",
                {
                    "revision": 1,
                    "chat": None,
                    "inputs": {},
                    "queries": [],
                    "catalogue": catalogue,
                    "variant": None,
                },
            ),
        ):
            with self.subTest(action=action), self.assertRaises(PermissionError):
                self.app(prefix + action, payload)
        ordinary = self.app(prefix + "observe", fields | {"observation": manual()})
        self.assertTrue(ordinary["artefact"])
        self.access.settings[NORTH] = METHODS
        self.role(REVIEWER, REVIEWER)
        self.assertFalse(self.app(self.prefix() + "open", {})["workspace"]["access"]["shopify"])
        with self.assertRaises(PermissionError):
            self.app(self.prefix() + "product", catalogue)
        self.role(USER, USER)
        prefix = self.prefix()
        self.assertTrue(self.app(prefix + "open", {})["workspace"]["access"]["shopify"])
        self.assertTrue(self.app(prefix + "product", catalogue)["variants"])
        saved = self.app(
            prefix + "observe",
            fields | {"revision": ordinary["state"]["revision"], "observation": observation()},
        )
        self.assertTrue(saved["state"]["artefacts"][-1]["data"]["offer_check"]["meets"])

    def reader_data(self):
        document = overview()
        document["ai_overview"] = {
            "text_blocks": [{"snippet": CITED}],
            "references": [{"link": LINK}],
        }
        prefix = self.prefix()
        saved = self.app(
            prefix + "observe",
            {
                "revision": 1,
                "chat": None,
                "parent": None,
                "observation": {
                    "kind": "serpapi",
                    "data": document,
                    "capture": {"market": "GB"},
                    "comparison": {"target": "Hidden target"},
                },
            },
        )
        file = self.app(prefix + "upload", {"revision": 2, "name": "field.txt", "text": SOURCE})[
            "state"
        ]["files"][0]
        data = {
            "revision": 3,
            "artefact": saved["artefact"],
            "selection": {"claim": CITED, "citation": LINK, "file": file["id"]},
            "engine": "literal",
        }
        return prefix, data

    def deny_during_lock_wait(self, path, payload, revoke=None):
        folder = self.store.folder(NORTH)
        before = (folder / "project.json").read_bytes()
        history = self.store.settings_history(NORTH)
        entered = Event()
        writer = directory._writer

        def waiting(path):
            entered.set()
            return writer(path)

        with ThreadPoolExecutor(max_workers=1) as pool, patch.object(directory, "_writer", waiting):
            with directory.LOCK:
                response = pool.submit(self.app, path, payload)
                self.assertTrue(entered.wait(5))
                if revoke:
                    revoke()
                else:
                    self.role(USER, USER)
            with self.assertRaises(PermissionError):
                response.result(timeout=5)
        self.assertEqual((folder / "project.json").read_bytes(), before)
        self.assertEqual(self.store.settings_history(NORTH), history)

    def test_disabling_target_method_while_waiting_prevents_older_plan_save(self):
        self.role(USER, USER)
        older, _ = self.mixed_method_chat()

        def disable_visibility():
            self.access.settings[NORTH] = frozenset({FIT.plugin_id})

        self.deny_during_lock_wait(
            self.prefix() + "save-plan",
            self.plan_request(older["chat"], older["data"], self.store.read(NORTH)["revision"]),
            disable_visibility,
        )

    def test_settings_downgrade_waiting_for_writer_preserves_manifest_and_history(self):
        self.deny_during_lock_wait(
            self.prefix() + "settings",
            {"revision": 1, "name": "Changed", "instructions": "Revoked"},
        )

    def test_context_change_while_waiting_denies_upload_even_if_user_can_import(self):
        self.deny_during_lock_wait(
            self.prefix() + "upload", {"revision": 1, "name": "new.txt", "text": NOTE}
        )
        self.assertFalse(list((self.store.folder(NORTH) / "files").iterdir()))

    def test_revocation_after_staging_only_removes_the_unpublished_upload(self):
        prefix = self.prefix()
        self.app(prefix + "upload", {"revision": 1, "name": "saved.txt", "text": NOTE})
        folder = self.store.folder(NORTH)
        manifest = (folder / "project.json").read_bytes()
        bodies = set((folder / "files").iterdir())
        write = self.store._write

        def revoke(*args):
            self.assertEqual(len(list((folder / "files").iterdir())), len(bodies) + 1)
            self.session = None
            write(*args)

        with patch.object(self.store, "_write", revoke), self.assertRaises(PermissionError):
            self.app(
                prefix + "upload", {"revision": 2, "name": "rejected.txt", "text": "Withdrawn"}
            )
        self.assertEqual((folder / "project.json").read_bytes(), manifest)
        self.assertEqual(set((folder / "files").iterdir()), bodies)
        self.assertEqual(self.store.read(NORTH)["files"][0]["text"], NOTE)

    def test_context_change_while_waiting_prevents_reservation(self):
        prefix, data = self.reader_data()
        preview = self.app(prefix + "plan-reader", data)
        self.deny_during_lock_wait(
            prefix + "approve-reader", {"revision": 3, "approve": True, "id": preview["id"]}
        )

    def test_revoked_result_publication_uses_only_restricted_accounting(self):
        prefix, data = self.reader_data()
        preview = self.app(prefix + "plan-reader", data)
        save = directory._save

        def downgrade(path, raw, authorize=None):
            if path.name == "project.json" and b'"status": "assessed"' in raw:
                self.role(USER, USER)
            save(path, raw, authorize)

        with patch.object(directory, "_save", downgrade), self.assertRaises(PermissionError):
            self.app(
                prefix + "approve-reader", {"revision": 3, "approve": True, "id": preview["id"]}
            )
        (receipt,) = self.store.read(NORTH)["citation_checks"]
        self.assertEqual(receipt["status"], "discarded")
        self.assertEqual(receipt["usage"], {"requests": 0})
        self.assertNotIn("result", receipt)

    def test_preview_cannot_be_reused_after_downgrade_even_with_new_context(self):
        prefix, data = self.reader_data()
        with self.assertRaises(PermissionError):
            self.app(prefix + "plan-reader", data | {"engine": "terra"})
        preview = self.app(prefix + "plan-reader", data)
        self.role(USER, USER)
        updated = self.prefix()
        for path in (prefix, updated):
            with self.assertRaises((ValueError, PermissionError)):
                self.app(
                    path + "approve-reader", {"revision": 3, "approve": True, "id": preview["id"]}
                )
        fresh = self.app(updated + "plan-reader", data)
        result = self.app(
            updated + "approve-reader", {"revision": 3, "approve": True, "id": fresh["id"]}
        )
        self.assertEqual(result["receipt"]["actor"], "avery")
        self.assertEqual(result["receipt"]["usage"], {"requests": 0})

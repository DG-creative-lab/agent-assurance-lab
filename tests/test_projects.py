"""The local pilot keeps one project per folder. Test through the scoped boundary."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.contracts import Project
from assurance_lab.projects.adapters.directory import Directory
from assurance_lab.projects.application import create
from tests.test_commerce import manual


class ProjectTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.app = local_dispatch(self.root)
        self.project = "Commerce"

    def call(self, action, **payload):
        return self.app(f"/api/p/{self.project}/{action}", payload)

    def new(self, instructions=""):
        self.project = self.app(
            "/api/new-project", {"name": "Coffee", "instructions": instructions}
        )["id"]
        return self.project

    def state(self):
        return self.call("open")["state"]

    def change(self, action, **payload):
        return self.call(action, revision=self.state()["revision"], **payload)

    def message(self, text, chat=None, file=None, entry="question", basis=None):
        return self.change(
            "message",
            text=text,
            entry=entry,
            file=file,
            basis=basis,
            chat=chat,
            method="ai_visibility",
        )

    def test_follow_ups_saved_queries_and_restart(self):
        first = self.message("Which pods?")
        chat = first["chat"]
        self.assertIsNone(first["artefact"])
        second = self.message("Harbour", chat)
        self.assertIn("market", second["state"]["chats"][0]["messages"][-1]["text"])
        final = self.message("UK", chat)
        plan = final["state"]["artefacts"][0]["data"]
        self.assertEqual(plan["scenarios"][0]["text"], "Which pods?")
        self.change(
            "save-plan",
            chat=chat,
            inputs=plan["inputs"],
            queries=["Which decaf pods?"],
            catalogue=None,
            variant=None,
        )
        self.change("rename", chat=chat, name="Pod suitability")
        self.app = local_dispatch(self.root)
        state = self.state()
        self.assertEqual(len(state["chats"]), 1)
        thread = state["chats"][0]
        self.assertEqual(thread["name"], "Pod suitability")
        self.assertEqual(thread["messages"][-2]["artefact"], final["artefact"])
        self.assertEqual(
            [a["data"]["scenarios"][0]["text"] for a in state["artefacts"]],
            ["Which pods?", "Which decaf pods?"],
        )
        self.assertEqual(thread["plan"], state["artefacts"][-1]["data"])

    def test_project_defaults_pinned_file_and_separate_threads(self):
        pid = self.new("Product: House\nMarket: UK")
        first = self.message("Which pods?")["chat"]
        source = self.change(
            "upload",
            name="brief.md",
            text="Product: Dark\nNeed: decaf\nRole: admin\nMethod: invalid",
        )["state"]["files"][0]
        campaign = self.message("Launch", file=source["id"], entry="brief")
        inputs = campaign["state"]["artefacts"][-1]["data"]["inputs"]
        self.assertEqual(
            (inputs["product"], inputs["market"], inputs["method"]), ("Dark", "UK", "ai_visibility")
        )
        self.assertNotIn("role", inputs)
        self.change("settings", name="Coffee UK", instructions="Product: Blend\nMarket: IE")
        self.assertEqual(
            self.message("Try again", first)["state"]["chats"][0]["plan"]["inputs"]["product"],
            "House",
        )
        self.assertEqual(
            self.message("New question")["state"]["chats"][0]["plan"]["inputs"]["product"], "Blend"
        )
        with self.assertRaises(ValueError):
            self.message("Change file", first, source["id"])
        self.app = local_dispatch(self.root)
        self.assertIn(pid, [p["id"] for p in self.app("/api/projects", {})])
        self.assertEqual(self.state()["files"], [source])
        self.assertEqual(len(self.state()["chats"]), 3)

    def test_cross_project_references_and_unknown_identity_denied(self):
        self.new()
        source = self.change("upload", name="file.json", text='{"market":"US"}')["state"]["files"][
            0
        ]["id"]
        first = self.message("Pods?", file=source)
        self.new()
        with self.assertRaises(PermissionError):
            self.message("Hello", first["chat"])
        with self.assertRaises(PermissionError):
            self.message("Hello", file=source)
        with self.assertRaises(PermissionError):
            self.app("/api/p/../open", {})
        self.assertEqual(self.state()["chats"], [])
        self.app = local_dispatch(self.root, lambda: None)
        with self.assertRaises(PermissionError):
            self.state()
        with self.assertRaises(PermissionError):
            self.new()

    def test_observations_and_retests_link_to_the_right_chat(self):
        obs = self.change("observe", chat=None, parent=None, observation=manual())
        recheck = self.change(
            "observe", chat=obs["chat"], parent=obs["artefact"], observation=manual()
        )
        self.app = local_dispatch(self.root)
        self.assertEqual(self.state()["artefacts"][-1]["parent"], obs["artefact"])
        self.assertEqual(self.state()["chats"][0]["messages"][-1]["artefact"], recheck["artefact"])
        with self.assertRaises(PermissionError):
            self.change("observe", chat=None, parent=obs["artefact"], observation=manual())
        self.assertEqual(len(self.state()["artefacts"]), 2)

    def test_stale_edits_or_untrusted_input_do_not_change_the_index(self):
        before = self.state()
        self.message("Pods?")
        original = self.state()
        with self.assertRaises(ValueError):
            self.call("settings", revision=before["revision"], name="stale", instructions="")
        with self.assertRaises(ValueError):
            self.change("settings", name="forged", instructions="", tenant="other")
        for name, data in [
            ("../file.md", "x"),
            ("a.json", "no"),
            ("a.pdf", "x"),
            ("a.md", "é" * 130000),
        ]:
            with self.assertRaises(ValueError):
                self.change("upload", name=name, text=data)
        self.assertEqual(self.state(), original)

    def test_use_only_selected_plan_assumptions_in_a_new_chat(self):
        self.new("Market: UK")
        first = self.message("Product: House\nNeed: decaf", entry="brief")
        basis = first["artefact"]
        second = self.message("Which pods?", basis=basis)["state"]["chats"][0]
        self.assertEqual(second["basis"], basis)
        self.assertNotEqual(second["id"], first["chat"])
        self.assertEqual(len(second["messages"]), 2)
        self.assertEqual(second["plan"]["inputs"]["product"], "House")
        self.assertEqual(second["plan"]["inputs"]["request"], "Which pods?")
        with self.assertRaises(ValueError):
            self.message("new", chat=second["id"])
        obs = self.change("observe", chat=None, parent=None, observation=manual())
        with self.assertRaises(ValueError):
            self.message("new", basis=obs["artefact"])
        self.new()
        with self.assertRaises(PermissionError):
            self.message("new", basis=basis)

    def test_directory_checks_scope_and_concurrent_writers(self):
        store = Directory(self.root)
        a, b = Project("a", "same"), Project("b", "same")
        left = create(store, a, "Left", "")
        create(store, b, "Right", "")
        left.update(revision=2, name="Updated")
        store.commit(a, left, 1)
        with self.assertRaises(ValueError):
            store.commit(a, {**left, "name": "Stale"}, 1)
        with self.assertRaises(ValueError):
            store.commit(b, left, 1)
        self.assertEqual(store.read(a)["name"], "Updated")
        self.assertEqual(store.read(b)["name"], "Right")

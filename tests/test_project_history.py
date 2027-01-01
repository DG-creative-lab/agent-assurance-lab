"""Offline integrity and recovery contracts at the project boundary."""

import json
import unittest
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.contracts import Project
from assurance_lab.projects.adapters import directory
from assurance_lab.projects.application import create, project_snapshot
from assurance_lab.projects.domain import history, knowledge
from assurance_lab.projects.domain.history import ContentError, LegacyProject
from tests.test_commerce import manual
from tests.test_validation import CLAIM, NOTE


class HistoryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.app = local_dispatch(self.root)
        self.store = directory.Directory(self.root)
        self.project = Project("local", "Commerce")
        self.folder = self.store.folder(self.project)
        self.manifest = self.folder / "project.json"

    def call(self, action, **payload):
        return self.app("/api/p/Commerce/" + action, payload)

    def upload(self, revision=1, body=NOTE):
        result = self.call("upload", revision=revision, name="file.md", text=body)
        return result["state"]["files"][-1]

    def message(self, revision, chat=None):
        return self.call(
            "message",
            revision=revision,
            chat=chat,
            text="Which pods?",
            file=None,
            basis=None,
            entry="question",
            method="ai_visibility",
        )

    def test_history_survives_restart_and_follows_the_effective_chat_settings(self):
        self.call("settings", revision=1, name="North", instructions="Product: House\nMarket: GB")
        first = self.message(2)
        self.call("settings", revision=3, name="South", instructions="Product: Blend\nMarket: IE")
        self.message(4, first["chat"])
        self.message(5)
        self.app = local_dispatch(self.root)
        state = self.call("open")["state"]
        self.assertNotIn("settings_history", state)
        self.assertEqual(state["settings_revision"], 4)
        history = self.call("settings-history", revision=6)["history"]
        self.assertEqual(
            [(h["revision"], h["name"]) for h in history],
            [(1, "Commerce"), (2, "North"), (4, "South")],
        )
        self.assertEqual(
            [h["instructions"] for h in history],
            ["", "Product: House\nMarket: GB", "Product: Blend\nMarket: IE"],
        )
        self.assertEqual(
            [(a["settings_revision"], a["data"]["inputs"]["product"]) for a in state["artefacts"]],
            [(2, "House"), (2, "House"), (4, "Blend")],
        )
        for chat, revision in zip(state["chats"], (4, 2), strict=True):
            self.assertEqual(chat["context"]["settings_revision"], revision)
            self.assertTrue(all(m["settings_revision"] == revision for m in chat["messages"]))
        with self.assertRaises(ValueError):
            self.call("settings", revision=3, name="Lost update", instructions="")
        with self.assertRaises(ValueError):
            self.call("settings-history", revision=3)
        self.assertEqual(self.call("settings-history", revision=6)["history"], history)

    def test_history_has_its_own_current_access_check_and_scoped_revisions(self):
        with self.assertRaises(PermissionError):
            self.app("/api/chats/settings-history", {"revision": 1})
        for action in ("settings-history", "export"):
            with self.assertRaises(PermissionError):
                project_snapshot(
                    self.project,
                    self.store,
                    Mock(side_effect=["avery", PermissionError()]),
                    action,
                    {"revision": 1},
                )
            with self.assertRaises(PermissionError):
                local_dispatch(self.root, identity=lambda: None)(
                    "/api/p/Commerce/" + action, {"revision": 1}
                )
        a, b = Project("north", "pilot"), Project("south", "pilot")
        for project, name in ((a, "North"), (b, "South")):
            state = create(self.store, project, name, name)
            state.update(revision=2, files=[{**knowledge("a.md", NOTE), "id": "same"}])
            self.store.commit(project, state, 1)
        for project, name in ((a, "North"), (b, "South")):
            result = project_snapshot(
                project, self.store, lambda: "avery", "settings-history", {"revision": 2}
            )
            self.assertEqual(result["history"][0]["instructions"], name)
        left, right = (self.store.read(p)["files"][0] for p in (a, b))
        self.assertNotEqual(left["content"]["revision"], right["content"]["revision"])
        (self.store.folder(a) / "files/same.txt").write_text("Changed")
        with self.assertRaises(ContentError):
            self.store.read(a)
        self.assertEqual(self.store.read(b)["files"], [right])

    def test_edited_or_truncated_history_fails_and_cannot_be_upgraded_as_legacy(self):
        self.call("settings", revision=1, name="First", instructions="Old")
        self.call("settings", revision=2, name="Next", instructions="New")
        raw = self.manifest.read_bytes()
        for mutation in ("edit", "omit"):
            value = json.loads(raw)
            if mutation == "edit":
                value["settings_history"][1]["instructions"] = "Altered"
            else:
                del value["settings_history"][1]
            self.manifest.write_text(json.dumps(value))
            with self.assertRaises(ContentError):
                self.call("settings-history", revision=3)
            with self.assertRaises(ValueError):
                self.call("upgrade-project", baseline="invented")

    def test_damaged_settings_do_not_block_other_projects_after_restart(self):
        healthy = self.app("/api/new-project", {"name": "Healthy", "instructions": ""})
        state = json.loads(self.manifest.read_bytes())
        state["settings_history"][0]["name"] = "Untrusted name"
        self.manifest.write_text(json.dumps(state))
        app = local_dispatch(self.root)
        available, unavailable = app("/api/projects", {})
        self.assertEqual(available, healthy)
        self.assertEqual(unavailable["id"], "Commerce")
        self.assertTrue(unavailable["unavailable"])
        self.assertNotIn("Untrusted name", str(unavailable))
        self.assertEqual(app(f"/api/p/{healthy['id']}/open", {})["state"]["name"], "Healthy")
        with self.assertRaises(ContentError):
            app("/api/p/Commerce/open", {})

    def test_concurrent_settings_edits_have_one_winner(self):
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        ready = Barrier(2)

        def update(name):
            store = directory.Directory(self.root)
            state = store.read(self.project)
            ready.wait(timeout=5)
            state.update(name=name, revision=2)
            try:
                store.commit(self.project, state, 1)
            except ValueError as exc:
                self.assertIn("another tab", str(exc))
                return None
            return name

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(update, ["Left", "Right"]))
        self.assertEqual(results.count(None), 1)
        history = self.call("settings-history", revision=2)["history"]
        self.assertEqual(
            [entry["name"] for entry in history], ["Commerce", next(filter(bool, results))]
        )

    def test_missing_provenance_and_link_substitution_do_not_trigger_legacy_adoption(self):
        doc = self.upload()
        original = self.manifest.read_bytes()
        index = json.loads(original)
        del index["files"][0]["content"]
        self.manifest.write_text(json.dumps(index))
        with self.assertRaises(ContentError):
            self.call("open")
        self.manifest.write_bytes(original)
        path = self.folder / "files" / (doc["id"] + ".txt")
        target = self.root / "outside.txt"
        path.rename(target)
        path.symlink_to(target)
        with self.assertRaises(ContentError):
            self.call("download", revision=2, file=doc["id"])
        with self.assertRaises(ContentError):
            next(self.store.file_snapshot(self.project)[2])

    def test_original_bytes_survive_while_decisions_use_normalised_text(self):
        raw = "Market: GB\r\nProduct: Café\rNeed: pods\n"
        original = self.upload(body=raw)
        duplicate = self.upload(2, raw)
        normal = self.upload(3, raw.replace("\r\n", "\n").replace("\r", "\n"))
        self.app = local_dispatch(self.root)
        files = self.call("open")["state"]["files"]
        self.assertEqual(files, [original, duplicate, normal])
        self.assertEqual(len({item["content"]["revision"] for item in files}), 3)
        self.assertEqual({item["text"] for item in files}, {normal["text"]})
        self.assertNotIn("_original", original)
        self.assertEqual(original["content"]["format"], "md")
        self.assertEqual(original["content"]["bytes"], len(raw.encode()))
        self.assertEqual(original["content"]["sha256"], sha256(raw.encode()).hexdigest())
        self.assertNotEqual(original["content"]["sha256"], normal["content"]["sha256"])
        self.assertEqual(self.call("download", revision=4, file=original["id"])["text"], raw)
        with self.assertRaises(ValueError):
            self.call("download", revision=2, file=original["id"])
        with self.assertRaises(PermissionError):
            self.call("download", revision=4, file="foreign")
        path = self.folder / "files" / (original["id"] + ".txt")
        path.write_bytes(normal["text"].encode())
        with self.assertRaises(ContentError):
            self.call("open")

    def test_bom_is_preserved_only_in_original_bytes_including_json(self):
        for revision, (name, text) in enumerate(
            [("note.txt", "Product: Café"), ("note.json", '{"Product": "Café"}')], 1
        ):
            raw = "\ufeff" + text + "\r\n"
            self.call("upload", revision=revision, name=name, text=raw)
            item = self.call("open")["state"]["files"][-1]
            self.assertEqual(item["text"], text + "\n")
            self.assertEqual(item["content"]["sha256"], sha256(raw.encode()).hexdigest())
            self.assertEqual(item["content"]["bytes"], len(raw.encode()))
            download = self.call("download", revision=revision + 1, file=item["id"])
            self.assertEqual(download["text"].encode(), raw.encode())

    def test_changed_or_missing_bytes_never_reach_lazy_reads_search_reviews_or_exports(self):
        doc = self.upload()
        path = self.folder / "files" / (doc["id"] + ".txt")
        query = {"revision": 2, "text": "Alder", "method": "auto"}
        hit = self.call("suggest", **query)["matches"][0]
        self.assertEqual(self.call("validate", revision=2, claim=CLAIM)["action"], "supported")
        for raw in (NOTE.replace("49", "94").encode(), b"\xff", None):
            with self.subTest(raw=raw):
                before = self.store.read(self.project)
                _, _, lazy = self.store.file_snapshot(self.project)
                if raw is None:
                    path.unlink()
                else:
                    path.write_bytes(raw)
                with self.assertRaises(ContentError):
                    next(lazy)
                for action, payload in (
                    ("open", {}),
                    ("export", {"revision": 2}),
                    ("download", {"revision": 2, "file": doc["id"]}),
                    ("validate", {"revision": 2, "claim": CLAIM}),
                    ("suggest", query),
                    ("review-match", dict(query, review_key=hit["review_key"], value="useful")),
                    ("lab-history", {"revision": 2}),
                ):
                    with self.subTest(action=action), self.assertRaises(ContentError):
                        self.call(action, **payload)
                before["revision"] += 1
                with self.assertRaises(ContentError):
                    self.store.commit(self.project, before, 2)
                path.write_bytes(NOTE.encode())
                self.assertEqual(self.call("open")["state"]["revision"], 2)

    def test_artefact_bytes_are_verified_before_parsing_or_export(self):
        saved = self.call("observe", revision=1, chat=None, parent=None, observation=manual())
        item = saved["state"]["artefacts"][0]
        path = self.folder / "artefacts" / (item["id"] + ".json")
        original = path.read_bytes()
        self.assertEqual(item["settings_revision"], 1)
        self.assertEqual(item["content"]["format"], "json")
        self.assertEqual(item["content"]["sha256"], sha256(original).hexdigest())
        self.assertEqual(
            self.call("export", revision=2)["state"]["artefacts"][0]["data"], json.loads(original)
        )
        for body in (original + b" ", b'{"changed":true}', None):
            if body is None:
                path.unlink()
            else:
                path.write_bytes(body)
            for action, payload in (
                ("open", {}),
                ("export", {"revision": 2}),
                ("lab-history", {"revision": 2}),
                ("cite-probe", {"revision": 2, "id": item["id"], "review": {}}),
            ):
                with self.subTest(action=action), self.assertRaises(ContentError):
                    self.call(action, **payload)
        path.write_bytes(original)
        self.assertEqual(self.call("open")["state"]["revision"], 2)

    def test_capacity_includes_new_content_pins_and_history_before_any_publication(self):
        state = self.store.read(self.project)
        state.update(revision=2, files=[knowledge("notes.md", "x" * 250_000) for _ in range(63)])
        self.store.commit(self.project, state, 1)
        before = self.manifest.read_bytes()
        files = set((self.folder / "files").iterdir())
        state.update(revision=3)
        with self.assertRaisesRegex(ValueError, "space for a collection receipt"):
            self.store.commit(self.project, state | {"probes": [{"status": "pending"}]}, 2)
        state["files"].append(knowledge("last.md", "x"))
        spare = 16_000_000 - len(json.dumps(state, ensure_ascii=False).encode())
        # The caller's provisional state fits. Its generated metadata will not.
        state["files"][-1]["text"] += "y" * (spare - 100)
        with self.assertRaisesRegex(ValueError, "16 MB"):
            self.store.commit(self.project, state, 2)
        state["files"][-1] = knowledge("over.md", "z" * 250_000)
        with self.assertRaisesRegex(ValueError, "16 MB"):
            self.store.commit(self.project, state, 2)
        self.assertEqual(set((self.folder / "files").iterdir()), files)
        self.assertEqual(self.manifest.read_bytes(), before)
        self.call("settings", revision=2, name="Healthy", instructions="Still editable")

    @patch.object(history, "PROJECT_LIMIT_BYTES", 1_300_000)
    def test_each_pending_receipt_keeps_its_own_space_until_closed(self):
        state = self.store.read(self.project)
        for ledger in ("probes", "collections", "citation_checks", "evidence_runs"):
            state[ledger] = [{"id": ledger, "status": "pending"}]
        state["collections"].append({"id": "second", "status": "pending"})
        state.update(revision=2)
        self.store.commit(self.project, state, 1)

        # Five pending reads, including two from the same ledger, reserve 1.25 MB.
        other = directory.Directory(self.root)
        state = other.read(self.project)
        state.update(revision=3, files=[knowledge("first.txt", "x" * 240_000)])
        with self.assertRaisesRegex(ValueError, "space for a collection receipt"):
            other.commit(self.project, state, 2)
        self.assertFalse(any((self.folder / "files").iterdir()))
        state["collections"][-1]["status"] = "unknown"
        other.commit(self.project, state, 2)

        # Closing one releases just its own allowance. The next edit still cannot fit.
        state.update(revision=4)
        state["files"].append(knowledge("second.txt", "y" * 100_000))
        with self.assertRaisesRegex(ValueError, "space for a collection receipt"):
            other.commit(self.project, state, 3)
        self.store.discard_pending_read(
            self.project, "probes", state["probes"][0], {"requests": 1}, 42
        )
        latest = other.read(self.project)
        self.assertEqual(latest["probes"][0]["status"], "discarded")
        latest.update(revision=5, files=state["files"])
        other.commit(self.project, latest, 4)

    def test_discard_cannot_consume_another_receipts_allowance(self):
        state = self.store.read(self.project)
        pending = {"id": "first", "status": "pending"}
        state.update(revision=2, collections=[pending, pending | {"id": "second"}])
        self.store.commit(self.project, state, 1)
        before = self.manifest.read_bytes()
        with (
            patch.object(directory, "RECEIPT_RESERVE_BYTES", 1),
            self.assertRaisesRegex(ValueError, "exceeds its reserved space"),
        ):
            self.store.discard_pending_read(
                self.project, "collections", pending, {"requests": 1}, 42
            )
        self.assertEqual(self.manifest.read_bytes(), before)

    def test_capacity_sees_the_new_settings_entry_and_original_text_before_staging(self):
        state = self.store.read(self.project)
        raw = "\ufeffCafé\r\n"
        item = knowledge("note.md", raw)
        state.update(revision=2, name="Renamed", files=[item | {"_original": raw}])
        with (
            patch.object(directory, "check_capacity", side_effect=ValueError("full")) as check,
            patch.object(directory, "_publish") as publish,
            self.assertRaisesRegex(ValueError, "full"),
        ):
            self.store.commit(self.project, state, 1)
        publish.assert_not_called()
        snapshot = check.call_args.args[0]
        self.assertEqual([r["revision"] for r in snapshot["settings_history"]], [1, 2])
        self.assertEqual(snapshot["settings_revision"], 2)
        self.assertEqual(snapshot["files"][0]["text"], raw)
        self.assertNotIn("_original", snapshot["files"][0])
        self.assertEqual(snapshot["files"][0]["content"]["bytes"], len(raw.encode()))
        self.assertEqual(self.store.read(self.project)["revision"], 1)

    def test_interrupted_publication_cannot_replace_or_adopt_an_unrelated_staged_file(self):
        state = self.store.read(self.project)
        item = knowledge("a.md", NOTE)
        state.update(revision=2, files=[item])
        original = self.manifest.read_bytes()
        with (
            patch.object(self.store, "_write", side_effect=OSError("interrupted")),
            self.assertRaises(OSError),
        ):
            self.store.commit(self.project, state, 1)
        self.assertEqual(self.manifest.read_bytes(), original)
        self.assertFalse(directory.Directory(self.root).read(self.project)["files"])
        path = self.folder / "files" / (item["id"] + ".txt")
        path.write_text("Unrelated")
        with self.assertRaises(ContentError):
            self.store.commit(self.project, state, 1)
        self.assertEqual(path.read_text(), "Unrelated")
        path.write_text(NOTE)
        self.store.commit(self.project, state, 1)
        self.assertEqual(self.store.read(self.project)["files"], [item])
        self.assertEqual(len(self.store.settings_history(self.project)[1]), 1)

    def test_legacy_upgrade_is_explicit_recoverable_and_cannot_invent_history(self):
        doc = self.upload()
        path = self.folder / "files" / (doc["id"] + ".txt")
        old = json.loads(self.manifest.read_bytes())
        for field in ("schema", "settings_revision", "settings_history"):
            del old[field]
        old.update(name="Legacy", instructions="Only current value")
        del old["files"][0]["content"]
        old["chats"] = [
            {"id": "old", "messages": [{"role": "assistant", "text": "Legacy decision"}]}
        ]
        original = json.dumps(old).encode()
        self.manifest.write_bytes(original)
        preview = self.call("open")
        self.assertEqual(set(preview), {"legacy"})
        self.assertEqual(self.manifest.read_bytes(), original)
        with self.assertRaises(LegacyProject):
            self.store.file_snapshot(self.project)
        with self.assertRaises(LegacyProject):
            self.call("export", revision=2)
        baseline = preview["legacy"]["baseline"]
        path.write_text("Replaced")
        with self.assertRaises(ValueError):
            self.call("upgrade-project", baseline=baseline)
        path.write_text(NOTE)
        with (
            patch.object(directory.Directory, "_write", side_effect=OSError("interrupted")),
            self.assertRaises(OSError),
        ):
            self.call("upgrade-project", baseline=baseline)
        backup = self.folder / "project.legacy.json"
        self.assertEqual(backup.read_bytes(), original)
        self.assertEqual(self.manifest.read_bytes(), original)
        with self.assertRaises(PermissionError):
            self.store.upgrade(self.project, baseline, Mock(side_effect=[None, PermissionError()]))
        self.assertEqual(self.manifest.read_bytes(), original)
        state = self.call("upgrade-project", baseline=baseline)["state"]
        self.assertEqual(state["legacy_baseline"], 3)
        self.assertEqual(state["files"][0]["content"]["origin"], "legacy")
        self.assertEqual(state["chats"], old["chats"])
        self.assertEqual(path.read_bytes(), NOTE.encode())
        self.call("settings", revision=3, name="Edited", instructions="New")
        self.app = local_dispatch(self.root)
        history = self.call("settings-history", revision=4)["history"]
        self.assertEqual(
            [(row["revision"], row["origin"]) for row in history], [(3, "legacy"), (4, "edited")]
        )
        self.assertEqual(backup.read_bytes(), original)
        with self.assertRaises(ValueError):
            self.call("upgrade-project", baseline=baseline)
        path.write_text("Replaced again")
        with self.assertRaises(ContentError):
            self.call("open")

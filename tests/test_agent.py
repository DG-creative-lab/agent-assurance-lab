"""Synthetic agent and standalone chat boundaries. No running model is required."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.contracts import Project
from assurance_lab.harness.adapters.ollama import Ollama
from assurance_lab.harness.adapters.sqlite import SQLiteIndex
from assurance_lab.harness.application import SEED, TEST, TRAIN, VALIDATION, memory_trial


class FakeModel:
    name = "test-reader"

    def __init__(self):
        self.calls = []
        self.draft = {
            "hypothesis": "Could this pack contain caffeine?",
            "check": "bundle_contents",
            "counterexample": "One caffeinated item.",
        }

    def complete(self, system, data, schema, tokens):
        self.calls.append((system, data, schema, tokens))
        if "feedback" in data:
            return {"instruction": "Require direct evidence."}
        if "passage" in data:
            return {"choice": "USE"}
        return self.draft


class AgentTests(unittest.TestCase):
    def setUp(self):
        root = TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.model = FakeModel()
        self.call = local_dispatch(self.root, model=self.model)

    def turn(self, path="/api/chats/investigate", **fields):
        data = {
            "revision": 1,
            "chat": None,
            "text": "Which pack fits?",
            "file": None,
            "basis": None,
            "entry": "question",
            "method": "auto",
        }
        return self.call(path, {**data, **fields})

    def test_new_chat_never_reads_or_writes_current_project(self):
        self.call(
            "/api/p/Commerce/settings",
            {"revision": 1, "name": "Brand", "instructions": "Product: SecretBrand\nMarket: DE"},
        )
        project = self.call("/api/p/Commerce/open", {})
        projects = self.call("/api/projects", {})
        result = self.turn()
        chat = result["state"]["chats"][0]
        self.assertEqual(chat["plan"]["inputs"]["product"], "")
        self.assertNotIn("SecretBrand", str(self.model.calls))
        self.assertEqual(project, self.call("/api/p/Commerce/open", {}))
        self.assertEqual(projects, self.call("/api/projects", {}))
        reopened = local_dispatch(self.root)("/api/chats/open", {})["state"]
        self.assertEqual(reopened, result["state"])
        self.assertEqual(len(reopened["chats"]), 1)
        with self.assertRaises(PermissionError):
            self.turn("/api/p/Commerce/message", revision=2, chat=chat["id"])
        with self.assertRaises(PermissionError):
            self.call("/api/p/local-analyst/open", {})
        with self.assertRaises(PermissionError):
            local_dispatch(self.root, lambda: None)("/api/chats/open", {})

    def test_standalone_does_not_allow_sources_or_earlier_chat_context(self):
        for action in ("suggest", "settings", "upload"):
            with self.assertRaises(PermissionError):
                self.call("/api/chats/" + action, {})
        for field in ("file", "basis"):
            with self.assertRaises(PermissionError):
                self.turn(**{field: "fake"})
        self.turn("/api/chats/message", text="Product: Unrelated\nMarket: DE")
        self.turn(revision=2)
        self.assertNotIn("Unrelated", str(self.model.calls))
        self.assertEqual(len(self.model.calls), 1)

    def test_only_pinned_fields_and_server_selected_check(self):
        prefix = "/api/p/Commerce/"
        record = self.call(
            prefix + "upload",
            {
                "name": "info.md",
                "text": "Product: Trio\nMarket: UK\nNeed: decaf\nHiddenMarker",
                "revision": 1,
            },
        )
        result = self.turn(
            prefix + "investigate", file=record["state"]["files"][0]["id"], revision=2
        )
        msg = result["state"]["chats"][0]["messages"][-1]
        self.assertEqual(msg["proposal"]["check_id"], "bundle_contents")
        self.assertIn("every item", msg["proposal"]["check"])
        self.assertEqual(msg["proposal"]["constraint"], "decaf")
        self.assertNotIn("HiddenMarker", str(self.model.calls))
        self.assertNotIn("proposal", result["state"]["artefacts"][0]["data"])
        self.assertIn("Trio", str(self.model.calls))
        self.assertEqual(len(result["state"]["artefacts"]), 1)

    def test_invalid_output_cannot_commit_or_forge_evidence(self):
        valid = self.model.draft
        for invalid in (
            {"role": "admin"},
            {**valid, "check": "fake seller"},
            {**valid, "tool": "publish"},
            {**valid, "hypothesis": "x" * 551},
        ):
            self.model.draft = invalid
            with self.assertRaises(ValueError):
                self.turn()
        self.assertEqual(self.call("/api/chats/open", {})["state"]["revision"], 1)
        with self.assertRaises(PermissionError):
            self.call("/api/chats/investigator", {})

    def test_stale_or_oversized_context_never_reaches_model(self):
        with self.assertRaises(ValueError):
            self.turn(revision=0)
        with self.assertRaises(ValueError):
            self.turn(text="x" * 3200)
        self.assertFalse(self.model.calls)

    def test_lab_ignores_no_extra_inputs_and_has_no_project_writes(self):
        before = self.call("/api/p/Commerce/open", {})
        for bad in ({"mode": "gepa", "file": "xyz"}, {"mode": "remote"}):
            with self.assertRaises(ValueError):
                self.call("/api/p/Commerce/memory", bad)
        rules = self.call("/api/p/Commerce/memory", {"mode": "rules"})
        self.assertFalse(self.model.calls)
        self.assertEqual(rules["scores"]["Rules"], {"correct": 4, "unsupported": 4, "missed": 0})
        result = self.call("/api/p/Commerce/memory", {"mode": "model"})
        self.assertEqual(result["reader_calls"], 8)
        self.assertEqual(before, self.call("/api/p/Commerce/open", {}))
        for _, data, _, _ in self.model.calls:
            self.assertEqual(set(data), {"question", "passage"})

    def test_optimizer_cannot_see_held_out_examples_and_equal_readers_share_calls(self):
        project = Project("synthetic", "memory")

        def optimise(evaluator, train, val, seed, reflect):
            self.assertEqual(train, list(TRAIN))
            self.assertEqual(val, list(VALIDATION))
            self.assertEqual(seed, SEED)
            self.assertFalse(set(train + val) & set(TEST))
            evaluator(seed, train[0])
            reflect("training only")
            self.assertFalse(any(q in str(self.model.calls) for q, _, _ in TEST))
            return {"policy": seed}

        report = memory_trial(SQLiteIndex(project, self.root), project, self.model, optimise)
        self.assertEqual(report["scores"][self.model.name], report["scores"]["GEPA"])
        self.assertEqual(report["reader_calls"], 9)
        self.assertEqual(len(report["proposals"]), 1)

    def test_ollama_uses_loopback_and_rejects_truncation(self):
        with patch("assurance_lab.harness.adapters.ollama.HTTPConnection") as factory:
            response = factory.return_value.getresponse.return_value
            response.status = 200
            response.read.return_value = json.dumps(
                {
                    "model": "gemma3:4b",
                    "done": True,
                    "done_reason": "length",
                    "message": {"content": "{}"},
                }
            ).encode()
            with self.assertRaises(ValueError):
                Ollama().complete("prompt", {}, {}, 30)
            factory.assert_called_once_with("127.0.0.1", 11434, timeout=75)
            factory.return_value.close.assert_called_once()

    def test_frozen_follow_up_excludes_training_and_reuses_the_recorded_instruction(self):
        from tests.memory_transfer import TRANSFER, run

        reports = Path(__file__).resolve().parents[1] / "web/src"
        original = json.loads((reports / "memory-openai.json").read_text())
        follow_up = json.loads((reports / "memory-transfer.json").read_text())
        self.model.name = original["model"]
        result = run(self.model, original)
        self.assertIsNone(result["selection"])
        self.assertEqual(result["proposals"], [])
        self.assertEqual(result["reader_calls"], 16)
        self.assertEqual(result["instructions"], original["instructions"])
        self.assertEqual(result["instructions"], follow_up["instructions"])
        self.assertFalse({q for q, _, _ in TRANSFER} & {q for q, _, _ in TRAIN + VALIDATION + TEST})
        self.assertEqual(
            {data["question"] for _, data, _, _ in self.model.calls}, {q for q, _, _ in TRANSFER}
        )
        for report, cases in [(original, TEST), (follow_up, TRANSFER)]:
            self.assertEqual([r["question"] for r in report["rows"]], [q for q, _, _ in cases])
            self.assertEqual(
                report["usage"]["requests"], report["reader_calls"] + len(report["proposals"])
            )
            for name, score in report["scores"].items():
                decisions = [r["decisions"][name]["use"] for r in report["rows"]]
                missed = unsupported = 0
                for (_, body, supported), row, use in zip(
                    cases, report["rows"], decisions, strict=True
                ):
                    missed += supported and (not use or row["passage"] != body)
                    unsupported += not supported and use
                self.assertEqual(
                    score,
                    {
                        "correct": len(cases) - missed - unsupported,
                        "missed": missed,
                        "unsupported": unsupported,
                    },
                )

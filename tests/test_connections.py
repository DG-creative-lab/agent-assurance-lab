"""Personal and visitor funding boundaries. Test doubles only. No live API trials."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from assurance_lab.bootstrap import local_dispatch, local_workspace, openai_memory_experiment
from assurance_lab.harness.adapters.connections import Connections
from assurance_lab.harness.adapters.live import MODEL, development_key

OWNER = "sk-" + "a" * 42
VISITOR = "sk-" + "v" * 42
ROUTER = "sk-or-v1-" + "x" * 44
DRAFT = json.dumps(
    {"hypothesis": "All decaf?", "check": "bundle_contents", "counterexample": "Regular coffee."}
)
DIRECT = {
    "status": "completed",
    "output": [{"type": "message", "content": [{"type": "output_text", "text": DRAFT}]}],
}


def turn(revision=1):
    return {
        "revision": revision,
        "chat": None,
        "file": None,
        "basis": None,
        "text": "Which capsules?",
        "entry": "question",
        "method": "auto",
    }


class FundingTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.post = patch("assurance_lab.harness.adapters.live.post", return_value=DIRECT).start()
        self.addCleanup(patch.stopall)

    def test_dev_accepts_private_single_entry_or_private_reference(self):
        source = self.root / "source"
        settings = self.root / "config"
        settings.write_text("OPENAI_KEY_FILE=" + str(source))
        settings.chmod(0o600)
        source.write_text("IGNORED=example\\n\nOPENAI_API_KEY=" + OWNER)
        source.chmod(0o600)
        self.assertTrue(development_key(settings) == OWNER)
        source.chmod(0o644)
        self.assertIsNone(development_key(settings))
        source.chmod(0o600)
        source.write_text("OPENAI_API_KEY=" + OWNER + "\nOPENAI_API_KEY=" + VISITOR)
        self.assertIsNone(development_key(settings))
        link = self.root / "link"
        link.symlink_to(source)
        self.assertIsNone(development_key(link))

    def test_demo_boot_never_reads_personal_config(self):
        with (
            patch("assurance_lab.harness.adapters.live.development_key") as load,
            patch("assurance_lab.bootstrap.local_dispatch") as factory,
            patch("assurance_lab.commerce.adapters.http.serve"),
        ):
            local_workspace(demo=True)
            load.assert_not_called()
            self.assertIsNone(factory.call_args.kwargs["owner"])
            self.assertEqual(factory.call_args.args[0].name, "demo-projects")

    def test_owner_explicit_only_and_never_exposed(self):
        app = local_dispatch(self.root, owner=OWNER)
        initial = app("/api/chats/open", {})
        self.assertTrue(initial["workspace"]["connection"]["personal"])
        self.assertNotIn(OWNER, json.dumps(initial))
        with self.assertRaises(PermissionError):
            app("/api/chats/live", turn())
        app("/api/chats/message", turn())
        self.post.assert_not_called()
        result = app("/api/chats/live", turn(2), credentials=("personal", None, None))
        self.assertNotIn(OWNER, json.dumps(result))
        host, path, body, credential = self.post.call_args.args
        self.assertEqual((host, path, body["model"]), ("api.openai.com", "/v1/responses", MODEL))
        self.assertFalse(body["store"])
        self.assertTrue(credential == OWNER)
        self.assertNotIn(OWNER, json.dumps(body))
        self.assertEqual(self.post.call_count, 1)

    def test_demo_cannot_fall_back_to_developer_credit(self):
        app = local_dispatch(self.root, demo=True, owner=OWNER)
        self.assertFalse(app("/api/chats/open", {})["workspace"]["connection"]["personal"])
        for credentials in (
            None,
            ("personal", None, None),
            ("openai", None, None),
            ("openai", "Bearer " + ROUTER, None),
            ("openrouter", "Bearer " + VISITOR, None),
            ("openrouter", "Bearer " + ROUTER, "another"),
        ):
            with self.assertRaises((PermissionError, ValueError)):
                app("/api/chats/live", turn(), credentials=credentials)
        self.post.assert_not_called()
        app("/api/chats/live", turn(), credentials=("openai", "Bearer " + VISITOR, None))
        self.assertTrue(self.post.call_args.args[-1] == VISITOR)
        self.assertNotIn(VISITOR, json.dumps(app("/api/chats/open", {})))
        self.assertFalse(any(VISITOR in f.read_text() for f in self.root.rglob("*.json")))
        with self.assertRaises(PermissionError):
            app("/api/chats/live", turn(2))
        self.assertEqual(self.post.call_count, 1)

    def test_provider_error_cannot_persist_or_repeat(self):
        app = local_dispatch(self.root, demo=True)
        self.post.return_value = {"status": "incomplete", "error": VISITOR}
        with self.assertRaises(ValueError) as err:
            app("/api/chats/live", turn(), credentials=("openai", "Bearer " + VISITOR, None))
        self.assertNotIn(VISITOR, str(err.exception))
        self.assertEqual(self.post.call_count, 1)
        self.assertEqual(app("/api/chats/open", {})["state"]["chats"], [])

    def test_openrouter_is_pinned_to_one_provider(self):
        app = local_dispatch(self.root, demo=True)
        self.post.return_value = {
            "choices": [{"finish_reason": "stop", "message": {"content": DRAFT}}]
        }
        result = app(
            "/api/chats/live", turn(), credentials=("openrouter", "Bearer " + ROUTER, None)
        )
        host, _, data, _ = self.post.call_args.args
        self.assertEqual(host, "openrouter.ai")
        self.assertFalse(data["provider"]["allow_fallbacks"])
        self.assertEqual(data["provider"]["only"], ["openai"])
        self.assertNotIn(ROUTER, json.dumps(result))

    def test_pkce_expiry_state_replay_and_disconnect(self):
        connections = Connections(8767, demo=True)
        begin = connections.connect("begin", {})
        params = parse_qs(urlsplit(begin["url"]).query)
        self.assertEqual(params["code_challenge_method"], ["S256"])
        self.assertNotIn("code_verifier", params)
        response = {"ticket": begin["ticket"], "state": "other", "code": "test"}
        with patch(
            "assurance_lab.harness.adapters.connections.post", return_value={"key": ROUTER}
        ) as exchange:
            with self.assertRaises(ValueError):
                connections.connect("finish", response)
            exchange.assert_not_called()
            response["state"] = params["state"][0]
            reply = connections.connect("finish", response)
            self.assertNotIn(ROUTER, json.dumps(reply))
            handle = reply["handle"]
            with self.assertRaises(ValueError):
                connections.connect("finish", response)
            self.assertEqual(exchange.call_count, 1)
            self.assertEqual(connections.resolve("openrouter", None, handle).provider, "openrouter")
            with (
                patch(
                    "assurance_lab.harness.adapters.connections.time.monotonic",
                    return_value=float("inf"),
                ),
                self.assertRaises(ValueError),
            ):
                connections.resolve("openrouter", None, handle)
            connections.connect("forget", {"token": handle})
            with self.assertRaises(ValueError):
                connections.resolve("openrouter", None, handle)

    def test_synthetic_openai_run_is_scoped_counted_and_cli_only(self):
        def optimise(evaluate, train, validation, seed, reflect):
            for case in train:
                evaluate(seed, case)
            reflect("Only training feedback")
            return {"policy": seed, "winner": 0}

        def response(host, path, body, key, *, organization):
            self.assertEqual((host, path), ("api.openai.com", "/v1/responses"))
            self.assertEqual(body["model"], "gpt-6.1-terra")
            self.assertEqual(organization, "org-personal")
            self.assertTrue(key == OWNER)
            self.assertFalse(body["store"])
            schema = body["text"]["format"]["schema"]
            self.assertFalse(schema["additionalProperties"])
            fields = json.loads(body["input"])
            if "feedback" in fields:
                output = {"instruction": "Check for direct support."}
            else:
                self.assertEqual(set(fields), {"question", "passage"})
                output = {"choice": "SKIP"}
            return {
                "model": MODEL,
                "usage": {"input_tokens": 20, "output_tokens": 5},
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": json.dumps(output)}],
                    }
                ],
            }

        self.post.side_effect = response
        with (
            patch("assurance_lab.harness.adapters.live.development_key", return_value=OWNER),
            patch("assurance_lab.harness.adapters.gepa.optimise", side_effect=optimise),
        ):
            report = openai_memory_experiment("org-personal")
        self.assertEqual(
            report["usage"], {"requests": 13, "input_tokens": 260, "output_tokens": 65}
        )
        self.assertEqual(report["scores"][MODEL], report["scores"]["GEPA"])
        self.assertEqual(report["training_correct"], [2, None])
        self.assertNotIn(OWNER, json.dumps(report))
        self.assertNotIn("org-personal", json.dumps(report))
        for demo in [True, False]:
            app = local_dispatch(self.root, demo=demo, owner=OWNER)
            with self.assertRaises(ValueError):
                app("/api/p/Commerce/memory", {"mode": "openai"})
        self.assertEqual(self.post.call_count, 13)

    def test_missing_or_invalid_cli_configuration_cannot_make_requests(self):
        for key, org in [(None, "org-test"), (OWNER, ""), (OWNER, "org-X\nheader")]:
            with (
                patch("assurance_lab.harness.adapters.live.development_key", return_value=key),
                self.assertRaises(ValueError),
            ):
                openai_memory_experiment(org)
        self.post.assert_not_called()

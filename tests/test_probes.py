"""Fictional research questions and provider doubles. No paid calls."""

import json
import unittest
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.commerce.adapters import probes, serpapi
from assurance_lab.contracts import InvalidProviderCredentials
from assurance_lab.harness.adapters.live import MODEL, serpapi_key
from assurance_lab.projects.domain import history
from assurance_lab.projects.domain.history import ContentError
from assurance_lab.workspace.domain import VerifiedIdentity
from tests.test_commerce import overview as google_example

BASE = "/api/p/Commerce/"
OWNER = "sk-" + "z" * 40
GUEST = "sk-" + "v" * 40
SEARCH = "a" * 64
QUERY = "Which decaf pods fit an Original machine?"


def overview():
    data = google_example()
    data["search_parameters"]["q"] = QUERY
    return data


def response():
    return {
        "id": "resp_example",
        "object": "response",
        "status": "completed",
        "model": MODEL,
        "created_at": 1767225600,
        "usage": {"input_tokens": 54, "output_tokens": 79},
        "output": [
            {"type": "web_search_call", "status": "completed"},
            {
                "type": "message",
                "role": "assistant",
                "content": [
                    {
                        "type": "output_text",
                        "text": "Harbour pods. [1]",
                        "annotations": [
                            {
                                "type": "url_citation",
                                "start_index": 14,
                                "end_index": 17,
                                "url": "https://example.org/pods",
                            }
                        ],
                    }
                ],
            },
        ],
    }


class ProbeTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.openai = self.enterContext(patch.object(probes, "HTTPSConnection"))
        self.http = self.openai.return_value
        self.reply = self.http.getresponse.return_value
        self.reply.status = 200
        self.reply.read.return_value = json.dumps(response()).encode()
        self.google = self.enterContext(patch.object(serpapi, "HTTPSConnection"))
        self.search = self.google.return_value
        self.greply = self.search.getresponse.return_value
        self.greply.status = 200
        self.greply.read.return_value = json.dumps(overview()).encode()
        self.app = local_dispatch(self.root, owner=OWNER, search_key=SEARCH)

    def state(self):
        return self.app(BASE + "open", {})["state"]

    def plan(self, channel="responses", chat=None, **fields):
        self.revision = self.state()["revision"]
        return self.app(
            BASE + "plan-probe",
            {
                "revision": self.revision,
                "chat": chat,
                "probe": {
                    "channel": channel,
                    "question": QUERY,
                    "target": "Harbour",
                    "market": "UK",
                    **fields,
                },
            },
        )

    def approve(self, plan, credentials=None, **extra):
        return self.app(
            BASE + "approve-probe",
            {"id": plan["id"], "revision": self.revision, "approve": True, **extra},
            credentials=credentials,
        )

    def test_public_prompt_only_bounded_required_web_search_and_replay(self):
        plan = self.plan()
        self.assertFalse(plan["target_in_prompt"])
        self.assertEqual(plan["funding"], "personal")
        self.openai.assert_not_called()
        plan["question"] = "altered"
        result = self.approve(plan)
        self.openai.assert_called_once_with("api.openai.com", timeout=60)
        method, path, body, headers = self.http.request.call_args.args
        self.assertEqual((method, path), ("POST", "/v1/responses"))
        self.assertNotIn("Harbour", body)
        self.assertEqual(headers["Authorization"], "Bearer " + OWNER)
        request = json.loads(body)
        self.assertEqual(plan["model"], "gpt-6.1-terra")
        self.assertEqual(request["model"], plan["model"])
        self.assertEqual(request["input"], QUERY)
        self.assertIs(request["store"], False)
        self.assertEqual(request["max_tool_calls"], 1)
        self.assertEqual(request["max_output_tokens"], 1800)
        self.assertEqual(request["tool_choice"], "required")
        self.assertEqual(request["tools"][0]["user_location"]["country"], "GB")
        row = result["receipt"]
        self.assertEqual(row["status"], "observed")
        self.assertEqual(row["usage"]["input_tokens"], 54)
        self.assertEqual(row["usage"]["web_search_calls"], 1)
        report = result["state"]["artefacts"][0]["data"]
        self.assertEqual(report["capture"]["surface"], "OpenAI Responses API")
        self.assertEqual(report["inline_citations"][0]["start"], 14)
        self.assertTrue(report["mention"])
        self.assertIsNone(report["candidate_inclusion"])
        self.assertEqual(report["acquisition"]["origin"], "research_probe")
        self.assertNotIn(OWNER, json.dumps(result))
        self.app = local_dispatch(self.root, owner=OWNER)
        self.assertTrue(self.approve(plan)["duplicate"])
        self.http.request.assert_called_once()
        self.assertEqual(self.state()["probes"], [row])

    def concurrent_upload(self):
        # A second workspace writes after approval but before the provider responds.
        editor = local_dispatch(self.root, demo=True)
        state = editor(BASE + "open", {})["state"]
        self.assertEqual(state["probes"][-1]["status"], "pending")
        payload = {"revision": state["revision"], "name": "small.md", "text": "Fits"}
        editor(BASE + "upload", payload)
        large = {"revision": state["revision"] + 1, "name": "large.md", "text": "x" * 50_000}
        with self.assertRaisesRegex(ValueError, "space for a collection receipt"):
            editor(BASE + "upload", large)

    @patch.object(history, "PROJECT_LIMIT_BYTES", 300_000)
    def test_concurrent_upload_cannot_take_space_needed_to_finish_a_probe(self):
        plan = self.plan()

        def respond(size):
            self.concurrent_upload()
            return self.reply.read.return_value

        self.reply.read.side_effect = respond
        result = self.approve(plan)
        row = result["receipt"]
        self.assertEqual(row["status"], "observed")
        self.assertEqual(row["usage"]["input_tokens"], 54)
        self.assertEqual([f["name"] for f in result["state"]["files"]], ["small.md"])
        self.assertEqual(self.approve(plan)["receipt"], row)
        self.assertNotEqual(self.plan()["id"], plan["id"])
        self.app(
            BASE + "upload",
            {"revision": result["state"]["revision"], "name": "large.md", "text": "x" * 50_000},
        )
        self.http.request.assert_called_once()

    @patch.object(history, "PROJECT_LIMIT_BYTES", 300_000)
    def test_corruption_discards_the_answer_but_keeps_usage_and_unblocks_probes(self):
        self.app(BASE + "upload", {"revision": 1, "name": "notes.md", "text": "Original"})
        path = next((self.root / "local/Commerce/files").glob("*.txt"))
        plan = self.plan()

        def corrupt(size):
            self.concurrent_upload()
            path.write_bytes(b"Modified")
            return self.reply.read.return_value

        self.reply.read.side_effect = corrupt
        with self.assertRaises(ContentError):
            self.approve(plan)
        path.write_bytes(b"Original")
        self.app = local_dispatch(self.root, owner=OWNER)
        result = self.approve(plan)
        self.assertTrue(result["duplicate"])
        row = result["receipt"]
        self.assertEqual(row["status"], "discarded")
        self.assertEqual(
            row["usage"],
            {
                "requests": 1,
                "input_tokens": 54,
                "output_tokens": 79,
                "web_search_calls": 1,
                "completed_search_events": 1,
                "unresolved_search_events": 0,
            },
        )
        self.assertFalse(result["state"]["artefacts"])
        self.assertFalse(result["state"].get("observations"))
        self.assertNotIn("Harbour pods.", str(result))
        self.assertNotIn("resp_example", str(result))
        self.assertNotEqual(self.plan()["id"], plan["id"])
        self.http.request.assert_called_once()

    def test_benchmark_records_incomplete_events_without_counting_a_brand_omission(self):
        document = response()
        document["output"].insert(1, {"type": "web_search_call", "status": "searching"})
        self.reply.read.return_value = json.dumps(document).encode()
        result = self.approve(self.plan())
        receipt = result["receipt"]
        self.assertEqual(receipt["status"], "failed")
        self.assertIn("single completed", receipt["reason"])
        self.assertEqual(receipt["usage"]["web_search_calls"], 2)
        self.assertEqual(receipt["usage"]["completed_search_events"], 1)
        self.assertFalse(result["state"]["artefacts"])
        self.http.request.assert_called_once()

    def test_unavailable_model_is_diagnosable_without_provider_error_text(self):
        self.reply.status = 404
        result = self.approve(self.plan())
        self.assertEqual(result["receipt"]["status"], "failed")
        self.assertIn("404", result["receipt"]["reason"])
        self.reply.read.assert_not_called()

    def test_overview_second_request_preserves_parent_but_no_secrets(self):
        first = overview()
        first["ai_overview"] = {"page_token": "short-lived-token"}
        second = overview()
        second["search_metadata"]["id"] = "detail-id"
        second["search_parameters"]["engine"] = "google_ai_overview"
        self.greply.read.side_effect = [json.dumps(v).encode() for v in (first, second)]
        result = self.approve(self.plan("overview"))
        self.assertEqual(
            result["receipt"]["usage"], {"requests": 2, "provider_ids": ["google-1", "detail-id"]}
        )
        self.assertEqual(self.search.request.call_count, 2)
        initial, follow = [
            parse_qs(urlsplit(c.args[1]).query) for c in self.search.request.call_args_list
        ]
        self.assertEqual(initial["q"], [QUERY])
        self.assertEqual(initial["no_cache"], ["true"])
        self.assertEqual(initial["gl"], ["gb"])
        self.assertEqual(follow["engine"], ["google_ai_overview"])
        self.assertNotIn("q", follow)
        self.assertNotIn("short-lived-token", json.dumps(result))
        self.assertNotIn(SEARCH, json.dumps(result))
        self.assertEqual(result["state"]["observations"][0]["question"], QUERY)

    def test_overview_followup_rejects_conflicting_or_malformed_echoes(self):
        first = overview() | {"ai_overview": {"page_token": "short-lived-token"}}
        for i, change in enumerate(
            (
                {"q": "Another question"},
                {"gl": "us"},
                {"hl": "fr"},
                {"device": "mobile"},
                {"engine": "google_ai_mode"},
                {"page_token": "another-token"},
                [],
            )
        ):
            with self.subTest(change=change):
                second = overview()
                second["search_metadata"]["id"] = f"detail-{i}"
                second["search_parameters"] = (
                    {"engine": "google_ai_overview", **change}
                    if isinstance(change, dict)
                    else change
                )
                self.greply.read.side_effect = [json.dumps(v).encode() for v in (first, second)]
                result = self.approve(self.plan("overview"))
                self.assertEqual(result["receipt"]["status"], "failed")
                self.assertEqual(
                    result["receipt"]["usage"],
                    {"requests": 2, "provider_ids": ["google-1", f"detail-{i}"]},
                )
                self.assertEqual(result["state"]["observations"][-1]["status"], "failed")
                self.assertFalse(result["state"]["artefacts"])
                self.assertNotIn("short-lived-token", json.dumps(result))

    def test_overview_followup_allows_omitted_settings(self):
        first = overview() | {"ai_overview": {"page_token": "short-lived-token"}}
        second = overview()
        del second["search_parameters"]
        self.greply.read.side_effect = [json.dumps(v).encode() for v in (first, second)]
        result = self.approve(self.plan("overview"))
        self.assertEqual(result["receipt"]["status"], "observed")
        capture = result["state"]["artefacts"][0]["data"]["capture"]
        self.assertEqual((capture["question"], capture["market"]), (QUERY, "GB"))

    def test_google_ai_mode_distinct_from_overview_and_organic_only(self):
        data = overview()
        data.update(data.pop("ai_overview"))
        data["search_parameters"]["engine"] = "google_ai_mode"
        self.greply.read.return_value = json.dumps(data).encode()
        result = self.approve(self.plan("ai_mode"))
        self.assertEqual(result["receipt"]["status"], "observed")
        self.assertIn("engine=google_ai_mode", self.search.request.call_args.args[1])
        self.assertEqual(result["state"]["observations"][0]["surface"], "Google AI Mode")
        self.assertEqual(result["receipt"]["usage"]["requests"], 1)
        self.assertTrue(result["state"]["artefacts"][0]["data"]["capture"]["citations"])
        data.pop("text_blocks")
        data["quick_results"] = [{"title": "Harbour"}]
        self.greply.read.return_value = json.dumps(data).encode()
        for channel in ("ai_mode", "overview"):
            data["search_parameters"]["engine"] = (
                "google_ai_mode" if channel == "ai_mode" else "google"
            )
            self.greply.read.return_value = json.dumps(data).encode()
            result = self.approve(self.plan(channel))
            self.assertEqual(result["receipt"]["status"], "unavailable")
            self.assertIsNone(result["receipt"]["artefact"])
            self.assertEqual(len(result["state"]["artefacts"]), 1)
            self.assertEqual(result["receipt"]["usage"]["requests"], 1)

    def test_repeated_runs_and_reused_provider_id_do_not_inflate_mentions(self):
        first = self.approve(self.plan("overview"))
        chat = first["state"]["chats"][0]["id"]
        plan = self.plan("overview", chat=chat)
        self.assertEqual(plan["repetition"], 2)
        replay = self.approve(plan)
        self.assertEqual(replay["receipt"]["status"], "failed")
        second = overview()
        second["search_metadata"]["id"] = "unique"
        self.greply.read.return_value = json.dumps(second).encode()
        final = self.approve(self.plan("overview", chat=chat))["state"]
        self.assertEqual(len(final["chats"]), 1)
        self.assertEqual(len(final["artefacts"]), 2)
        self.assertEqual([r["repetition"] for r in final["observations"]], [1, 2, 3])

    def test_no_search_incomplete_synthetic_and_provider_failures_preserve_unknown(self):
        absent = response()
        absent["output"].pop(0)
        for document in (
            absent,
            response() | {"environment": "synthetic"},
            response() | {"status": "incomplete"},
        ):
            self.reply.read.return_value = json.dumps(document).encode()
            result = self.approve(self.plan())
            self.assertEqual(result["receipt"]["status"], "failed")
        for code, status in [(403, "denied"), (429, "failed"), (503, "failed")]:
            self.greply.status = code
            result = self.approve(self.plan("overview"))
            self.assertEqual(result["receipt"]["status"], status)
        self.http.request.side_effect = TimeoutError("secret")
        result = self.approve(self.plan())
        self.assertEqual(result["receipt"]["status"], "timed_out")
        self.assertNotIn("secret", json.dumps(result))
        self.assertEqual(result["state"]["chats"], [])
        self.assertEqual(len(result["state"]["observations"]), 7)

    def test_demo_keys_are_per_request_and_never_fall_back_to_owner(self):
        self.app = local_dispatch(self.root, demo=True, owner=OWNER, search_key=SEARCH)
        self.assertEqual(self.plan()["funding"], "own_key")
        for creds in (
            None,
            ("personal", None, None),
            ("serpapi", "Bearer " + SEARCH, None),
            ("openrouter", "Bearer " + GUEST, None),
        ):
            with self.assertRaises(PermissionError):
                self.approve(self.plan(), credentials=creds)
        self.openai.assert_not_called()
        result = self.approve(self.plan(), credentials=("openai", "Bearer " + GUEST, None))
        self.assertEqual(self.http.request.call_args.args[3]["Authorization"], "Bearer " + GUEST)
        self.assertNotIn(GUEST, json.dumps(result))
        self.assertNotIn(OWNER, json.dumps(result))
        self.assertEqual(self.plan("overview")["funding"], "own_key")
        self.approve(self.plan("overview"), credentials=("serpapi", "Bearer " + SEARCH, None))
        self.assertNotIn(SEARCH, json.dumps(self.state()))

    def test_malformed_one_use_key_never_reserves_or_dispatches(self):
        self.app = local_dispatch(self.root, demo=True)
        before = self.state()
        for channel, route in (("responses", "openai"), ("overview", "serpapi")):
            with self.subTest(channel=channel):
                plan = self.plan(channel)
                with self.assertRaises(InvalidProviderCredentials):
                    self.approve(plan, credentials=(route, "Bearer invalid", None))
                self.assertEqual(self.state(), before)
                with self.assertRaisesRegex(ValueError, "Preview expired"):
                    self.approve(plan, credentials=(route, "Bearer invalid", None))
        self.openai.assert_not_called()
        self.google.assert_not_called()

    def test_scope_permission_preview_expiry_and_fields_fail_closed(self):
        for fields in (
            {"model": "x"},
            {"question": OWNER},
            {"question": "test@example.org"},
            {"target": " "},
            {"market": "UK/path"},
            {"origin": "shopper"},
            {"channel": "chatgpt"},
        ):
            with self.assertRaises(ValueError):
                self.plan(**fields)
        with self.assertRaises(PermissionError):
            self.app("/api/chats/plan-probe", {})
        plan = self.plan()
        with self.assertRaises(PermissionError):
            self.approve(plan, approve=1)
        with self.assertRaises(ValueError):
            self.approve(plan, question="changed")
        with (
            patch("assurance_lab.projects.application.monotonic", return_value=float("inf")),
            self.assertRaises(ValueError),
        ):
            self.approve(plan)
        plan = self.plan()
        with patch("assurance_lab.bootstrap.INSTALLED", ()), self.assertRaises(PermissionError):
            self.approve(plan)
        self.app(BASE + "settings", {"revision": 1, "name": "Revised", "instructions": ""})
        with self.assertRaises(ValueError):
            self.approve(plan)
        self.openai.assert_not_called()

    def test_revocation_between_search_and_followup_never_sends_second_request(self):
        actor = VerifiedIdentity("local", "preview", datetime(2099, 1, 1, tzinfo=UTC))
        self.app = local_dispatch(self.root, lambda: actor, search_key=SEARCH)

        def revoke(size):
            nonlocal actor
            actor = None
            return json.dumps(overview() | {"ai_overview": {"page_token": "pending"}}).encode()

        self.greply.read.side_effect = revoke
        plan = self.plan("overview")
        with self.assertRaises(PermissionError):
            self.approve(plan)
        self.search.request.assert_called_once()
        self.app = local_dispatch(self.root, search_key=SEARCH)
        self.assertEqual(self.state()["probes"][0]["status"], "pending")
        with self.assertRaises(ValueError):
            self.plan("overview")
        result = self.app(BASE + "close-probe", {"revision": 2, "id": plan["id"]})
        self.assertEqual(result["receipt"]["status"], "unknown")
        self.assertFalse(result["state"]["artefacts"])

    def test_serpapi_key_only_from_private_file(self):
        path = self.root / "config"
        path.write_text("SERPAPI_API_KEY=" + SEARCH)
        path.chmod(0o644)
        self.assertIsNone(serpapi_key(path))
        path.chmod(0o600)
        self.assertEqual(serpapi_key(path), SEARCH)
        path.write_text(("SERPAPI_API_KEY=" + SEARCH + "\n") * 2)
        self.assertIsNone(serpapi_key(path))

    def test_wrong_query_or_leaked_key_is_never_stored(self):
        other = overview()
        other["search_parameters"]["q"] = "Another question"
        leaked = overview()
        leaked["ai_overview"]["text_blocks"][0]["snippet"] = SEARCH
        for data in (other, leaked):
            self.greply.read.return_value = json.dumps(data).encode()
            result = self.approve(self.plan("overview"))
            self.assertEqual(result["receipt"]["status"], "failed")
            self.assertNotIn(SEARCH, json.dumps(result))
            self.assertFalse(result["state"]["artefacts"])

    def test_free_only_workspace_checks_account_before_sending_any_question(self):
        self.app = local_dispatch(self.root, search_key=SEARCH, free_search_only=True)
        free = {"plan_id": "free", "account_status": "Active", "plan_searches_left": 2}
        for account in (
            free | {"plan_id": "starter"},
            free | {"plan_searches_left": 1, "total_searches_left": 200},
            free | {"account_status": "Inactive"},
            {},
        ):
            self.search.request.reset_mock()
            self.greply.read.return_value = json.dumps(account).encode()
            plan = self.plan("overview")
            self.assertTrue(plan["free_only"])
            row = self.approve(plan)["receipt"]
            self.assertEqual(row["status"], "failed")
            self.assertEqual(row["usage"]["requests"], 0)
            self.search.request.assert_called_once()
            self.assertEqual(urlsplit(self.search.request.call_args.args[1]).path, "/account.json")
            self.assertNotIn(SEARCH, json.dumps(row))
        self.greply.read.side_effect = [
            json.dumps(free | {"api_key": SEARCH, "account_email": "test@example.org"}).encode(),
            json.dumps(overview()).encode(),
        ]
        row = self.approve(self.plan("overview"))["receipt"]
        self.assertEqual(row["status"], "observed")
        self.assertEqual(row["usage"]["account_checks"], 1)
        self.assertEqual(row["usage"]["requests"], 1)
        self.assertNotIn(SEARCH, json.dumps(row))
        self.assertNotIn("test@example.org", json.dumps(row))

    def test_free_only_check_stays_local_to_personal_search_funding(self):
        self.app = local_dispatch(self.root, owner=OWNER, search_key=SEARCH, free_search_only=True)
        self.assertNotIn("free_only", self.plan("responses"))
        self.app = local_dispatch(self.root, demo=True, search_key=SEARCH, free_search_only=True)
        self.assertNotIn("free_only", self.plan("ai_mode"))
        self.search.request.assert_not_called()

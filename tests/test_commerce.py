"""Local product evidence, controlled evaluations and provider response contracts."""

import io
import json
import unittest
from dataclasses import replace
from unittest.mock import patch

from assurance_lab.bootstrap import commerce_dispatch
from assurance_lab.commerce.adapters import search_console, serpapi
from assurance_lab.commerce.adapters.imports import read_case
from assurance_lab.commerce.application import evaluate
from assurance_lab.commerce.ports import Methods
from assurance_lab.plugins.ai_visibility.domain import included
from assurance_lab.plugins.recommendation_fit.domain import fits
from assurance_lab.workspace.domain import Role
from tests.test_evidence import example_workspace
from tests.test_workspace import NORTH, session

METHODS = frozenset({"ai_visibility", "recommendation_fit"})


def manual():
    return {
        "kind": "manual",
        "capture": {
            "surface": "Meta Muse",
            "market": "UK",
            "captured": "2026-01-01",
            "question": "Decaf pods",
            "answer": "Harbour decaf costs £12.50.",
        },
        "comparison": {
            "target": "Harbour",
            "required": "Decaf",
            "offered": "decaf",
            "quoted": "12.50",
            "landed": "13",
            "expected_sku": "A",
            "selected_sku": "B",
        },
    }


def overview():
    return {
        "search_metadata": {
            "id": "google-1",
            "status": "Success",
            "created_at": "2026-01-01 03:00:00 UTC",
        },
        "search_parameters": {"engine": "google", "q": "Decaf pods", "gl": "gb", "hl": "en"},
        "ai_overview": {
            "text_blocks": [{"snippet": "Harbour"}, {"list": [{"snippet": "decaf costs £12.50."}]}],
            "references": [{"link": "https://example.org/"}],
        },
    }


class CommerceTests(unittest.TestCase):
    def setUp(self):
        self.workspace = example_workspace()
        self.workspace.entitlements["north"] = METHODS
        self.workspace.settings[NORTH] = METHODS
        self.actor = session()
        self.dispatch = commerce_dispatch(lambda: self.actor, self.workspace, NORTH)

    def test_published_case_is_attributed_and_never_implies_a_purchase(self):
        case = self.dispatch("/api/start", {})["case"]
        self.assertEqual(case["delta"], "79.92")
        self.assertIn("Which?", case["capture"]["source"])
        self.assertIn("which.co.uk", case["capture"]["citations"][0])
        for key in ("purchase", "handoff", "candidate_inclusion"):
            self.assertIsNone(case[key])

    def test_independent_methods_and_variant_override(self):
        for enabled in (METHODS, {"ai_visibility"}, {"recommendation_fit"}):
            self.workspace.settings[NORTH] = frozenset(enabled)
            report = self.dispatch("/api/review", manual())
            self.assertIs(report["mention"], True if "ai_visibility" in enabled else None)
            self.assertIs(report["fit"], True if "recommendation_fit" in enabled else None)
            self.assertEqual(report["delta"], "0.50")
            self.assertFalse(report["handoff"])
            self.assertEqual(report["owner"], "Storefront team")
            self.assertIsNone(report["candidate_inclusion"])
            self.assertIsNone(report["purchase"])

    def test_disabling_visibility_blocks_traffic_and_removes_candidate_scores(self):
        self.workspace.settings[NORTH] = frozenset({"recommendation_fit"})
        with self.assertRaises(PermissionError):
            self.dispatch("/api/traffic", {})
        for row in self.dispatch("/api/lab", {}):
            self.assertIsNone(row["included"])
            self.assertIsNotNone(row["fit"])
            self.assertEqual(row["eligible"], 0)
        self.workspace.settings[NORTH] = frozenset({"ai_visibility"})
        for row in self.dispatch("/api/lab", {}):
            self.assertIsNone(row["fit"])
            self.assertIsNotNone(row["included"])
        self.workspace.entitlements["north"] = frozenset()
        for route in ("start", "traffic", "lab", "review"):
            with self.assertRaises(PermissionError):
                self.dispatch("/api/" + route, {})

    def test_reject_unsubstantiated_annotations_and_invalid_prices(self):
        for edit in (
            {"required": "regular"},
            {"offered": "wrong"},
            {"quoted": "12.55"},
            {"currency": "USD"},
            {"landed": "NaN"},
            {"target": " "},
            {"destination": "javascript:alert(1)"},
            {"destination": "https://secret@example.org/"},
        ):
            case = manual()
            case["comparison"].update(edit)
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                self.dispatch("/api/review", case)

    def test_unknowns_and_no_hidden_candidate_inference_from_a_mention(self):
        case = manual()
        case["comparison"] = {"target": "Har"}
        case["capture"]["surface"] = "OpenAI Dots"
        report = self.dispatch("/api/review", case)
        self.assertFalse(report["mention"])
        for key in ("fit", "handoff", "delta", "purchase", "candidate_inclusion"):
            self.assertIsNone(report[key])
        self.assertIsNone(included("A", None))
        self.assertIsNone(fits({"system": "Original"}, {}))
        self.assertFalse(fits({"system": "Original"}, {"system": "Vertuo"}))

    def test_no_synthetic_or_authority_fields_in_investigations(self):
        for extras in (
            {"environment": "synthetic"},
            {"tenant_id": "south"},
            {"data": {"format": "synthetic-answer/v1"}},
            {"kind": "serpapi", "data": {"environment": "synthetic"}},
            {"candidate_inclusion": True},
        ):
            with self.subTest(extras=extras), self.assertRaises(ValueError):
                self.dispatch("/api/review", manual() | extras)
        with self.assertRaises(PermissionError):
            self.dispatch("/api/lab", manual())

    def test_current_membership_gate_and_reviewer_restrictions(self):
        self.actor = session("reviewer")
        self.assertIn("case", self.dispatch("/api/start", {}))
        for path in ("/api/review", "/api/lab", "/api/traffic"):
            with self.assertRaises(PermissionError):
                self.dispatch(path, {})
        self.actor = session()
        self.workspace.memberships[0] = replace(self.workspace.memberships[0], role=Role.REVIEWER)
        with self.assertRaises(PermissionError):
            self.dispatch("/api/review", manual())
        self.workspace.memberships.clear()
        with self.assertRaises(PermissionError):
            self.dispatch("/api/start", {})

    def test_paired_fixtures_are_separate_and_repeat_across_catalogues(self):
        cases = self.dispatch("/api/lab", {})
        self.assertEqual(len(cases), 4)
        self.assertEqual(len({r["category"] for r in cases}), 2)
        for source, fixed in (cases[:2], cases[2:]):
            self.assertEqual(
                (source["included"], source["fit"], source["handoff"]), (False, False, True)
            )
            self.assertEqual(
                (fixed["included"], fixed["fit"], fixed["handoff"]), (True, True, False)
            )
            self.assertEqual((source["eligible"], fixed["eligible"], fixed["matches"]), (0, 1, 1))
            self.assertEqual(fixed["environment"], "synthetic")
            self.assertIn("corrected link", fixed["recheck"])

    def test_agent_port_receives_only_delivered_candidates_and_unknown_is_ineligible(self):
        seen = []

        def abstain(mission, candidates):
            seen.append(tuple(candidates))

        results = evaluate(Methods(None, included, fits), abstain)
        self.assertEqual(seen, [("B", "C", "D"), ("A", "B", "C", "D")] * 2)
        self.assertTrue(all(not x["eligible"] and x["fit"] is None for x in results))
        with self.assertRaises(ValueError):
            evaluate(Methods(None, included, fits), lambda *_: "A")


class ProviderTests(unittest.TestCase):
    def test_openai_export_reports_model_and_citations_without_confusing_consumer_ui(self):
        data = {
            "object": "response",
            "status": "completed",
            "id": "resp_1",
            "model": "test-model",
            "created_at": 1767225600,
            "output": [
                {"type": "web_search_call"},
                {
                    "type": "message",
                    "role": "assistant",
                    "content": [
                        {
                            "type": "output_text",
                            "text": "Harbour decaf costs £12.50.",
                            "annotations": [
                                {"type": "url_citation", "url": "https://example.org/pods"}
                            ],
                        }
                    ],
                },
            ],
        }
        payload = manual() | {"kind": "responses", "data": data}
        capture, _ = read_case(payload)
        self.assertEqual(capture.surface, "OpenAI Responses API")
        self.assertEqual(capture.citations, ("https://example.org/pods",))
        self.assertEqual(capture.model, "test-model")
        self.assertEqual(capture.captured, "2026-01-01")
        data["status"] = "incomplete"
        with self.assertRaises(ValueError):
            read_case(payload)

    def test_profound_uses_one_tracked_run_and_keeps_the_provider_attribution(self):
        row = {
            "model": {"name": "ChatGPT"},
            "run_id": "test-run",
            "date": "2026-05-01",
            "region": "United States",
            "prompt": "Which pods?",
            "response": "Example decaf",
            "citations": ["https://example.org/pods"],
        }
        payload = manual() | {"kind": "profound", "data": {"data": [row]}}
        capture, _ = read_case(payload)
        self.assertEqual((capture.surface, capture.source), ("ChatGPT", "Profound export"))
        self.assertEqual((capture.reference, capture.market), ("test-run", "United States"))
        self.assertEqual(capture.question, row["prompt"])
        self.assertEqual(capture.citations, tuple(row["citations"]))
        for rows in ([], [row, row], [row | {"citations": ["javascript:bad"]}]):
            with self.assertRaises(ValueError):
                read_case(payload | {"data": {"data": rows}})

    def test_serpapi_requires_overview_text_not_organic_results(self):
        data = overview()
        payload = manual() | {"kind": "serpapi", "data": data}
        capture, _ = read_case(payload)
        self.assertEqual(capture.answer, "Harbour\ndecaf costs £12.50.")
        self.assertEqual(capture.citations, ("https://example.org/",))
        self.assertEqual(capture.context, "gb · en")
        data["ai_overview"]["text_blocks"] = [{"text_blocks": [{"snippet": "Nested"}]}]
        self.assertEqual(read_case(payload)[0].answer, "Nested")
        data["ai_overview"] = {"page_token": "pending"}
        with self.assertRaises(ValueError):
            read_case(payload)

    @patch("sys.argv", ["serpapi", "decaf", "--country", "gb", "--language", "en"])
    @patch("sys.stderr", new_callable=io.StringIO)
    @patch.object(serpapi, "getpass")
    @patch.object(serpapi, "fetch")
    def test_serpapi_cli_requires_explicit_billing_before_credentials(self, fetch, prompt, err):
        with self.assertRaises(SystemExit) as error:
            serpapi.main()
        self.assertEqual(error.exception.code, 2)
        self.assertIn("--allow-billable-search", err.getvalue())
        prompt.assert_not_called()
        fetch.assert_not_called()

    @patch.object(serpapi, "_get")
    def test_serpapi_token_followup_preserves_query_and_discards_secret(self, get):
        first = overview() | {"ai_overview": {"page_token": "short-lived"}}
        second = overview()
        second["search_parameters"]["engine"] = "google_ai_overview"
        get.side_effect = [first, second]
        export = serpapi.fetch("Decaf pods", "gb", "en", "desktop", "fake-secret")
        self.assertEqual(get.call_count, 2)
        self.assertEqual(
            get.call_args.args[0], {"engine": "google_ai_overview", "page_token": "short-lived"}
        )
        self.assertNotIn("fake-secret", json.dumps(export))
        self.assertNotIn("short-lived", json.dumps(export))
        self.assertEqual(export["search_parameters"]["q"], "Decaf pods")

    @patch.object(serpapi, "_get")
    def test_serpapi_export_rejects_mislabeled_followup(self, get):
        first = overview() | {"ai_overview": {"page_token": "short-lived"}}
        second = overview()
        second["search_parameters"] = {"engine": "google_ai_overview", "gl": "us"}
        get.side_effect = [first, second]
        with self.assertRaises(ValueError):
            serpapi.fetch("Decaf pods", "gb", "en", "desktop", "fake")
        self.assertEqual(get.call_count, 2)

    @patch.object(serpapi, "_get")
    def test_no_retries_when_overview_missing(self, get):
        get.return_value = overview() | {"ai_overview": {}}
        with self.assertRaises(ValueError):
            serpapi.fetch("Decaf pods", "gb", "en", "desktop", "fake")
        get.assert_called_once()

    @patch.object(search_console, "HTTPSConnection")
    def test_search_console_is_page_scoped_and_never_an_answer(self, connection):
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        response.read.return_value = (
            b'{"rows":[{"keys":["https://example.org/p"],"clicks":3,"impressions":51}]}'
        )
        export = search_console.fetch(
            "sc-domain:example.org", "2026-09-01", "2026-09-30", "test-secret"
        )
        self.assertIn("sc-domain%3Aexample.org", client.request.call_args.args[1])
        self.assertNotIn("test-secret", json.dumps(export))
        self.assertEqual(export["request"]["scope"], "generativeAi")
        self.assertEqual(search_console.performance(export)["rows"][0]["clicks"], 3)
        export["request"]["scope"] = "all"
        with self.assertRaises(ValueError):
            search_console.performance(export)
        client.close.assert_called_once()

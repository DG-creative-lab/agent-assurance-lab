"""Offline regressions for incomplete search traces and claim-level source checks."""

import json
import unittest
from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.commerce.adapters import probes, serpapi
from assurance_lab.commerce.domain.quality import (
    VIEWER,
    check_citation,
    inspect,
    reference_kind,
    scoring_text,
    snapshots,
)
from tests.test_probes import BASE, OWNER, QUERY, SEARCH, overview, response

TODAY = date(2026, 12, 27)
PAGE = "https://example.org/pods?variant=2"
LINK = PAGE + "&utm_source=openai#details"
BODY = "This pack includes regular and decaf pods."
CLAIM = "The entire pack is decaf."
SOURCE = f"""Record: web
Source: {PAGE}
Product: Harbour mixed pack
Market: GB
Captured: 2026-01-01
Review_by: 2099-01-01

{BODY}"""
CAPTURE = {"market": "GB", "answer": CLAIM, "surface": "Google AI Mode", "citations": [LINK]}
CHECK = {"claim": CLAIM, "citation": LINK, "file": "a", "quote": BODY, "verdict": "contradicts"}


class QualityTests(unittest.TestCase):
    def test_replay_preserves_coverage_and_exclusions(self):
        from tests.quality_audit import audit, mixed_pack

        self.assertEqual(
            audit(),
            {
                "reviewed": 65,
                "cleaned": 40,
                "mentions_changed": 0,
                "candidate": 213,
                "navigation": 44,
                "nonproduction": 1,
            },
        )
        self.assertEqual(mixed_pack()[3], {"retained": 4, "mentions": 0, "unknown": 4})

    def test_cleaning_is_narrow_and_idempotent(self):
        raw = f"[Highlight start] Harbour{VIEWER} [Highlight end] .\nPrice £12.50"
        clean = scoring_text("Google AI Overview", raw)
        self.assertEqual(clean, "Harbour.\nPrice £12.50")
        self.assertEqual(scoring_text("Google AI Mode", clean), clean)
        self.assertEqual(scoring_text("OpenAI Responses API", raw), raw)

    def test_references_are_candidates_only(self):
        for url in (
            "https://www.google.com/search?q=pods",
            "https://google.co.uk/url?q=x",
            "https://google.com/shopping/product/1",
        ):
            self.assertEqual(reference_kind(url), "navigation")
        self.assertEqual(reference_kind("https://www-staging.example.org/"), "nonproduction")
        self.assertEqual(reference_kind("https://example.org/search"), "candidate")
        files = [{"id": "a", "text": SOURCE}]
        result = check_citation(CAPTURE, files, CHECK, TODAY)
        self.assertFalse(result["verbatim"])
        self.assertEqual(result["source"], PAGE)
        self.assertEqual(inspect(CAPTURE, snapshots(files, TODAY))["sources"][0]["files"], ["a"])
        for edit in (
            {"citation": PAGE},
            {"claim": "invented"},
            {"quote": "Product: Harbour mixed pack"},
            {"file": "another"},
            {"verdict": "verified"},
            {"actor": "owner"},
        ):
            with self.assertRaises(ValueError):
                check_citation(CAPTURE, files, CHECK | edit, TODAY)

    def test_market_aliases_match_saved_pages_in_both_directions(self):
        for observed, saved in (
            ("GB", "UK"),
            ("UK", "GB"),
            ("United Kingdom", "uk"),
            ("CA", "Canada"),
        ):
            with self.subTest(observed=observed, saved=saved):
                capture = CAPTURE | {"market": observed}
                files = [{"id": "a", "text": SOURCE.replace("GB", saved)}]
                review = check_citation(capture, files, CHECK, TODAY)
                self.assertEqual(review["verdict"], "contradicts")
                info = inspect(capture, snapshots(files, TODAY))
                self.assertEqual(info["sources"][0]["files"], ["a"])
                self.assertEqual(capture["market"], observed)

    def test_expiry_market_variant_and_duplicate_headers_fail_closed(self):
        for old, new in (
            ("GB", "US"),
            ("variant=2", "variant=1"),
            ("2099", "2025"),
            ("2026", "2098"),
            ("Source:", "Source: https://example.org/\nSource:"),
            ("Record: web", "Record: merchant"),
        ):
            files = [{"id": "a", "text": SOURCE.replace(old, new)}]
            with self.assertRaises(ValueError):
                check_citation(CAPTURE, files, CHECK, TODAY)


class QualityFlowTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.app = local_dispatch(self.root, owner=OWNER, search_key=SEARCH)
        self.conn = self.enterContext(patch.object(probes, "HTTPSConnection"))
        self.google = self.enterContext(patch.object(serpapi, "HTTPSConnection"))
        for obj in (self.conn, self.google):
            obj.return_value.getresponse.return_value.status = 200

    def state(self):
        return self.app(BASE + "open", {})["state"]

    def run_one(self, data, channel="responses", target="Harbour"):
        conn = self.conn if channel == "responses" else self.google
        conn.return_value.getresponse.return_value.read.return_value = json.dumps(data).encode()
        rev = self.state()["revision"]
        plan = self.app(
            BASE + "plan-probe",
            {
                "chat": None,
                "revision": rev,
                "probe": {"question": QUERY, "channel": channel, "target": target, "market": "GB"},
            },
        )
        return self.app(
            BASE + "approve-probe", {"revision": rev, "id": plan["id"], "approve": True}
        )

    def test_review_queue_is_isolated_replay_safe_and_never_scores(self):
        data = response()
        data["output"].insert(1, {"type": "web_search_call", "status": "searching"})
        result = self.run_one(data)
        receipt = result["receipt"]
        state = result["state"]
        self.assertEqual(receipt["quarantine"]["capture"]["answer"], "Harbour pods. [1]")
        self.assertNotIn("mention", receipt["quarantine"])
        self.assertEqual(state["observations"][0]["status"], "failed")
        self.assertFalse(state["artefacts"] or state["chats"])
        payload = {"id": receipt["id"], "revision": state["revision"], "review": "retest"}
        for edit in ({"review": "promote"}, {"revision": 1}, {"actor": "admin"}):
            with self.assertRaises(ValueError):
                self.app(BASE + "resolve-probe", payload | edit)
        with self.assertRaises(PermissionError):
            self.app("/api/chats/resolve-probe", payload)
        other = self.app("/api/new-project", {"name": "Other", "instructions": ""})
        with self.assertRaises(PermissionError):
            self.app("/api/p/" + other["id"] + "/resolve-probe", payload | {"revision": 1})
        saved = self.app(BASE + "resolve-probe", payload)["state"]
        self.conn.assert_called_once()
        self.app = local_dispatch(self.root, owner=OWNER)
        row = self.state()["probes"][0]
        self.assertEqual(row["resolution"]["decision"], "retest")
        with self.assertRaises(ValueError):
            self.app(BASE + "resolve-probe", payload | {"revision": saved["revision"]})
        duplicate = self.run_one(response())["receipt"]
        self.assertEqual(duplicate["status"], "failed")
        self.assertNotIn("quarantine", duplicate)
        self.assertFalse(self.state()["artefacts"])

    def test_invalid_incomplete_and_secret_responses_never_enter_queue(self):
        for status, extra, body in (
            ("incomplete", "searching", "text"),
            ("completed", "failed", "text"),
            ("completed", "completed", "text"),
            ("completed", "searching", OWNER),
            ("completed", "searching", " "),
        ):
            data = response()
            data["status"] = status
            data["output"][-1]["content"][0]["text"] = body
            data["output"].insert(1, {"type": "web_search_call", "status": extra})
            result = self.run_one(data)
            self.assertNotIn("quarantine", result["receipt"])
            self.assertNotIn(OWNER, json.dumps(result))
            self.assertEqual(result["receipt"]["status"], "failed")

    def test_claim_review_is_dated_and_bound_to_the_project(self):
        doc = overview()
        raw = CLAIM + VIEWER
        doc["ai_overview"] = {"text_blocks": [{"snippet": raw}], "references": [{"link": LINK}]}
        result = self.run_one(doc, "overview", "viewer")
        item = result["state"]["artefacts"][0]
        self.assertEqual(item["data"]["capture"]["answer"], raw)
        self.assertFalse(item["data"]["mention"])
        self.assertEqual(result["state"]["quality"][item["id"]]["clean"], CLAIM)
        saved = self.app(
            BASE + "upload",
            {"name": "Source.txt", "text": SOURCE, "revision": self.state()["revision"]},
        )["state"]
        file = saved["files"][0]["id"]
        fields = {"revision": saved["revision"], "id": item["id"], "review": CHECK | {"file": file}}
        with patch("assurance_lab.bootstrap.INSTALLED", ()), self.assertRaises(PermissionError):
            self.app(BASE + "cite-probe", fields)
        self.app(BASE + "cite-probe", fields)
        with self.assertRaises(ValueError):
            self.app(BASE + "cite-probe", fields)
        state = self.state()
        review = state["citation_reviews"][0]
        self.assertEqual(review["verdict"], "contradicts")
        self.assertEqual(review["actor"], "local-analyst")
        self.assertEqual(state["artefacts"][0]["data"]["capture"]["answer"], raw)
        self.assertNotIn(
            "quality", json.loads((self.root / "local/Commerce/project.json").read_text())
        )
        self.google.assert_called_once()

    def test_google_chrome_only_is_missing(self):
        doc = overview()
        doc["ai_overview"]["text_blocks"] = [{"snippet": VIEWER}]
        result = self.run_one(doc, "overview")
        self.assertEqual(result["receipt"]["status"], "unavailable")
        self.assertFalse(result["state"]["artefacts"])

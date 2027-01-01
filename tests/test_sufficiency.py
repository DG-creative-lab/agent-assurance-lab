"""Offline investigation checks, including replay of the frozen live study."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import local_dispatch, passage_skill
from assurance_lab.commerce.application.sufficiency import investigate_sources
from assurance_lab.commerce.application.validator import literal_reader, model_reader
from assurance_lab.commerce.domain.sufficiency import prepare
from assurance_lab.commerce.domain.validator import judge
from assurance_lab.harness.adapters.live import LiveModel
from tests.merchant_study import CASES, coverage, replay
from tests.shopping_comparison import read_study
from tests.test_evidence_quality import BODY, CAPTURE, CHECK, CLAIM, LINK, PAGE, SOURCE, TODAY
from tests.test_probes import BASE, GUEST, OWNER, overview

SELECTION = {"claim": CLAIM, "product": "Harbour mixed pack"}
OTHER = SOURCE.replace(PAGE, "https://example.org/terms").replace(BODY, CLAIM)


def plan(*texts):
    files = [{"id": str(i), "text": t} for i, t in enumerate(texts)]
    return prepare(CAPTURE, files, SELECTION, TODAY)


class SufficiencyTests(unittest.TestCase):
    def test_retrieval_is_citation_first_scoped_current_and_distinct(self):
        sources = plan(
            OTHER,
            SOURCE,
            SOURCE.replace("regular", " regular "),
            OTHER.replace("GB", "AU").replace(CLAIM, "Outside market"),
            OTHER.replace("2099", "2020").replace(CLAIM, "Expired"),
            OTHER.replace("https://example", "https://staging.example").replace(
                CLAIM, "Test listing"
            ),
            SOURCE.replace("variant=2", "variant=3").replace(BODY, "Wrong variant"),
            OTHER.replace("mixed pack", "other pack").replace(CLAIM, "Wrong product"),
        )
        self.assertEqual(
            [(s["file"], s["cited"]) for s in sources["sources"]], [("1", True), ("0", False)]
        )
        self.assertEqual(sources["remaining"], 0)
        for bad in ({"claim": "unseen"}, {"product": None}, {"urls": [LINK]}):
            with self.assertRaises(ValueError):
                prepare(CAPTURE, [], SELECTION | bad, TODAY)

    def test_market_aliases_include_cited_and_additional_pages_only_in_scope(self):
        files = [
            {"id": "cited", "text": SOURCE.replace("GB", "UK")},
            {"id": "extra", "text": OTHER},
            {
                "id": "foreign",
                "text": OTHER.replace("GB", "United States").replace(CLAIM, "US terms"),
            },
        ]
        for market in ("GB", "UK", "United Kingdom"):
            with self.subTest(market=market):
                evidence = prepare(CAPTURE | {"market": market}, files, SELECTION, TODAY)
                self.assertEqual(evidence["market"], "GB")
                self.assertEqual([s["file"] for s in evidence["sources"]], ["cited", "extra"])
                self.assertEqual(evidence["remaining"], 0)

    def test_offline_second_source_fills_a_gap(self):
        access = Mock()
        result = investigate_sources(plan(SOURCE, OTHER), literal_reader, access)
        self.assertEqual(access.call_count, 2)
        self.assertEqual([s["action"] for s in result["steps"]], ["read", "read"])
        self.assertEqual(result["decision"]["action"], "supports")

    def test_challenge_conflict_and_failure_are_not_votes(self):
        direct = {"reason": "opposite", "quote": BODY}
        for replies, count, expected in [
            ([direct, {"reason": "direct", "quote": CLAIM}], 2, "review"),
            ([{"reason": "conflict", "quote": ""}], 1, "review"),
            ([{"reason": "unclear", "quote": ""}], 1, "clarify"),
            ([{"reason": "scope", "quote": ""}, {"reason": "missing", "quote": ""}], 2, "scope"),
            ([{"reason": "opposite", "quote": "invented"}], 1, "review"),
            ([direct, OSError()], 2, "review"),
        ]:
            reader = Mock()
            reader.complete.side_effect = replies
            read = model_reader(reader, passage_skill().instructions)
            result = investigate_sources(plan(SOURCE, OTHER), read, lambda: None)
            self.assertEqual(reader.complete.call_count, count)
            self.assertEqual(result["decision"]["action"], expected)
            if replies[0] == direct:
                self.assertEqual(result["steps"][1]["action"], "challenge")
            if isinstance(replies[-1], OSError):
                self.assertEqual(result["status"], "failed")

    def test_passage_callback_cannot_change_case_or_supply_step_metadata(self):
        def replace(case):
            case["passage"] = case["claim"]
            return literal_reader(case)

        def inject(case):
            return {**literal_reader(case), "file": "unseen", "action": "challenge"}

        def invent(case):
            return literal_reader({**case, "passage": case["claim"]})

        for callback in (replace, inject, invent):
            with self.subTest(callback=callback.__name__):
                read = Mock(side_effect=callback)
                evidence = plan(SOURCE, OTHER)
                result = investigate_sources(evidence, read, lambda: None)
                read.assert_called_once()
                self.assertEqual(evidence, plan(SOURCE, OTHER))
                self.assertEqual(result["status"], "failed")
                self.assertEqual(result["decision"]["action"], "review")
                (step,) = result["steps"]
                self.assertEqual((step["action"], step["file"]), ("read", "0"))
                self.assertNotIn("assessment", step)

    def test_subsequent_read_cannot_change_an_earlier_assessment(self):
        first = {
            "status": "assessed",
            "assessment": judge({"passage": BODY}, {"reason": "opposite", "quote": BODY}),
        }

        def read(case):
            if case["passage"] == BODY:
                return first
            first["assessment"].update(verdict="supports", quote="invented")
            return literal_reader(case)

        result = investigate_sources(plan(SOURCE, OTHER), read, lambda: None)
        self.assertEqual([step["action"] for step in result["steps"]], ["read", "challenge"])
        self.assertEqual(result["decision"]["action"], "review")
        self.assertEqual(result["steps"][0]["assessment"]["quote"], BODY)
        self.assertEqual(result["steps"][0]["assessment"]["verdict"], "contradicts")

    def test_no_guessing_or_silent_truncation(self):
        read = Mock()
        for selection, action in [(SELECTION, "collect"), (SELECTION | {"product": ""}, "ask")]:
            p = prepare(CAPTURE, [], selection, TODAY)
            self.assertEqual(
                investigate_sources(p, read, lambda: None)["decision"]["action"], action
            )
        read.assert_not_called()
        for extra in ("Additional conditions", "x" * 8001):
            p = plan(SOURCE, OTHER, OTHER.replace(CLAIM, extra))
            result = investigate_sources(p, literal_reader, lambda: None)
            self.assertEqual(len(result["steps"]), 2)
            self.assertEqual(result["decision"]["action"], "review")


def response(reason, quote):
    return {
        "model": "gpt-6.1-terra",
        "status": "completed",
        "output": [
            {
                "type": "message",
                "content": [
                    {"type": "output_text", "text": json.dumps({"reason": reason, "quote": quote})}
                ],
            }
        ],
    }


class ProjectInvestigationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.app = local_dispatch(self.root, owner=OWNER)
        doc = overview()
        doc["ai_overview"] = {
            "text_blocks": [{"snippet": CLAIM + " Private context."}],
            "references": [{"link": LINK}],
        }
        self.aid = self.app(
            BASE + "observe",
            {
                "chat": None,
                "parent": None,
                "revision": 1,
                "observation": {
                    "kind": "serpapi",
                    "data": doc,
                    "capture": {"market": "GB"},
                    "comparison": {"target": "Hidden target"},
                },
            },
        )["artefact"]
        for i, body in enumerate((SOURCE, OTHER)):
            result = self.app(
                BASE + "upload", {"revision": i + 2, "name": f"page{i}.txt", "text": body}
            )
        self.files = result["state"]["files"]
        self.post = self.enterContext(patch("assurance_lab.harness.adapters.live.post"))
        self.post.side_effect = [response("opposite", BODY), response("direct", CLAIM)]

    def preview(self, engine="terra", product=SELECTION["product"]):
        return self.app(
            BASE + "plan-evidence",
            {
                "artefact": self.aid,
                "revision": 4,
                "engine": engine,
                "selection": SELECTION | {"product": product},
            },
        )

    def approve(self, preview, credentials=None):
        return self.app(
            BASE + "approve-evidence",
            {"approve": True, "id": preview["id"], "revision": 4},
            credentials=credentials,
        )

    def test_consent_is_bound_to_source_roster_and_replay(self):
        preview = self.preview()
        self.post.assert_not_called()
        self.assertEqual(len(preview["evidence"]["sources"]), 2)
        with patch("assurance_lab.bootstrap.INSTALLED", ()), self.assertRaises(PermissionError):
            self.approve(preview)
        row = self.approve(preview)["receipt"]
        self.assertEqual(row["decision"]["action"], "review")
        self.assertEqual(row["usage"]["requests"], 2)
        for field in ("tool", "skill", "skill_sha256", "reader_policy", "policy"):
            self.assertEqual(row["plan"][field], preview[field])
        self.assertEqual(preview["tool"], "read-passage/v1")
        self.assertEqual(preview["skill_sha256"], passage_skill().digest)
        self.assertTrue(self.approve(preview)["duplicate"])
        self.assertEqual(self.post.call_count, 2)
        self.assertNotIn("passage", row["plan"]["sources"][0])
        for call, passage in zip(self.post.call_args_list, [BODY, CLAIM], strict=True):
            request = call.args[2]
            self.assertNotIn("tools", request)
            self.assertEqual(request["instructions"], passage_skill().instructions)
            self.assertEqual(
                json.loads(request["input"]),
                SELECTION | {"passage": passage, "market": "GB", "captured": "2026-01-01"},
            )

    def test_reader_cannot_insert_next_passage_or_trigger_an_extra_read(self):
        def insert(model, instructions, evidence, schema, tokens):
            self.assertEqual(evidence["passage"], BODY)
            evidence["passage"] = CLAIM
            model.usage.update(requests=1, input_tokens=45, output_tokens=10)
            return {"reason": "direct", "quote": CLAIM}

        preview = self.preview()
        with patch.object(LiveModel, "complete", autospec=True, side_effect=insert) as call:
            receipt = self.approve(preview)["receipt"]
            self.assertEqual(receipt["status"], "failed")
            self.assertEqual(receipt["decision"]["action"], "review")
            self.assertEqual(
                receipt["usage"], {"requests": 1, "input_tokens": 45, "output_tokens": 10}
            )
            (step,) = receipt["steps"]
            self.assertEqual((step["action"], step["status"]), ("read", "failed"))
            self.assertNotIn("assessment", step)
            replayed = self.approve(preview)
            self.assertTrue(replayed["duplicate"])
            self.assertEqual(replayed["receipt"], receipt)
            call.assert_called_once()
        self.post.assert_not_called()

    def test_demo_funding_and_local_clarification(self):
        self.app = local_dispatch(self.root, owner=OWNER, demo=True)
        with self.assertRaises(PermissionError):
            self.approve(self.preview())
        row = self.approve(self.preview(), ("openai", "Bearer " + GUEST, None))["receipt"]
        self.assertNotIn(GUEST, json.dumps(row))
        self.assertEqual([c.args[-1] for c in self.post.call_args_list], [GUEST, GUEST])

    def test_unknown_product_needs_no_payment(self):
        result = self.approve(self.preview(product=""))
        self.assertEqual(result["receipt"]["decision"]["action"], "ask")
        self.assertFalse({"tool", "skill", "skill_sha256"} & result["receipt"]["plan"].keys())
        self.post.assert_not_called()

    def test_change_between_steps_blocks_next_request(self):
        def change(*args, **kwargs):
            path = self.root / "local/Commerce/files" / (self.files[1]["id"] + ".txt")
            path.write_text(OTHER + " New conditions.")
            return response("missing", "")

        self.post.side_effect = change
        row = self.approve(self.preview())["receipt"]
        self.post.assert_called_once()
        self.assertEqual(row["status"], "discarded")
        self.assertNotIn("decision", row)

    def test_revocation_after_first_read_blocks_challenge_and_delivery(self):
        def revoke(*args, **kwargs):
            self.enterContext(patch("assurance_lab.bootstrap.INSTALLED", ()))
            return response("opposite", BODY)

        self.post.side_effect = revoke
        with self.assertRaises(PermissionError):
            self.approve(self.preview())
        self.post.assert_called_once()

    def test_investigation_before_review_prevents_blind_comparison(self):
        result = self.approve(self.preview("literal"))
        selection = {"claim": CLAIM, "citation": LINK, "file": self.files[0]["id"]}
        rev = result["state"]["revision"]
        self.app(
            BASE + "cite-probe", {"id": self.aid, "revision": rev, "review": CHECK | selection}
        )
        p = self.app(
            BASE + "plan-reader",
            {
                "revision": rev + 1,
                "artefact": self.aid,
                "selection": selection,
                "engine": "literal",
            },
        )
        result = self.app(
            BASE + "approve-reader", {"revision": rev + 1, "id": p["id"], "approve": True}
        )
        self.assertEqual(result["state"]["reader_comparisons"][p["id"]], "later_review")
        self.post.assert_not_called()


class MerchantStudyTests(unittest.TestCase):
    def test_measured_sample_and_decision_replay(self):
        study = read_study()
        self.assertEqual({c["q"] for c in CASES}, set(range(1, 11)))
        for case in CASES:
            row = study[case["channel"]][case["q"], case["repeat"]]
            self.assertEqual(row["status"], "observed")
            self.assertEqual(case["question"], row["question"])
        self.assertEqual(coverage(), (65, 45, 61))
        self.assertEqual(
            replay(),
            {
                "cases": 14,
                "matches": 13,
                "changed": 0,
                "requests": 20,
                "median_ms": 1929.5,
                "total_ms": 41770,
                "second_ms": 14595,
            },
        )

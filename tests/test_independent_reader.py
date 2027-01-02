"""Citation checks perform one independent read. No live calls in CI."""

import json
import unittest
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import challenge_cases, local_dispatch, passage_skill
from assurance_lab.commerce.application.validator import SCHEMA, model_reader
from assurance_lab.commerce.domain.validator import judge
from assurance_lab.evaluation.adapters.archive import read_recording
from assurance_lab.harness.adapters.live import LiveModel
from assurance_lab.harness.adapters.skills import Skill, packaged_skill
from assurance_lab.projects import application
from assurance_lab.projects.domain.reader import comparisons
from tests.test_evidence_quality import BODY, CHECK, CLAIM, LINK, SOURCE
from tests.test_probes import BASE, GUEST, OWNER, overview


class IndependentReaderTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        self.app = local_dispatch(self.root, owner=OWNER)
        doc = overview()
        doc["ai_overview"] = {
            "text_blocks": [{"snippet": CLAIM + " Extra answer material."}],
            "references": [{"link": LINK}],
        }
        result = self.app(
            BASE + "observe",
            {
                "parent": None,
                "chat": None,
                "revision": 1,
                "observation": {
                    "kind": "serpapi",
                    "data": doc,
                    "capture": {"market": "GB"},
                    "comparison": {"target": "Hidden target"},
                },
            },
        )
        self.aid = result["artefact"]
        result = self.app(BASE + "upload", {"revision": 2, "name": "field.txt", "text": SOURCE})
        self.selection = {
            "claim": CLAIM,
            "citation": LINK,
            "file": result["state"]["files"][0]["id"],
        }
        self.post = self.enterContext(patch("assurance_lab.harness.adapters.live.post"))
        self.post.return_value = {
            "model": "gpt-6.1-terra",
            "status": "completed",
            "output": [
                {
                    "type": "message",
                    "content": [
                        {
                            "type": "output_text",
                            "text": json.dumps({"reason": "opposite", "quote": BODY}),
                        }
                    ],
                }
            ],
        }

    def state(self):
        return self.app(BASE + "open", {})["state"]

    def review(self, verdict):
        self.app(
            BASE + "cite-probe",
            {
                "revision": self.state()["revision"],
                "id": self.aid,
                "review": CHECK | self.selection | {"verdict": verdict, "quote": "regular"},
            },
        )

    def plan(self, engine="terra", **changes):
        rev = self.state()["revision"]
        result = self.app(
            BASE + "plan-reader",
            {
                "revision": rev,
                "artefact": self.aid,
                "selection": self.selection | changes,
                "engine": engine,
            },
        )
        return {"revision": rev, "id": result["id"], "approve": True}

    def run_check(self, engine="terra"):
        return self.app(BASE + "approve-reader", self.plan(engine))

    def test_blind_approval_and_replay(self):
        self.review("contradicts")
        request = self.plan()
        self.post.assert_not_called()
        result = self.app(BASE + "approve-reader", request)
        self.assertEqual(result["receipt"]["assessment"]["verdict"], "contradicts")
        self.assertEqual(result["state"]["reader_comparisons"][request["id"]], "agrees")
        self.assertTrue(self.app(BASE + "approve-reader", request)["duplicate"])
        self.post.assert_called_once()
        _, _, body, key = self.post.call_args.args
        plan = result["receipt"]["plan"]
        self.assertEqual((plan["plugin_id"], plan["plugin_version"]), ("ai_visibility", "0.1.0"))
        self.assertEqual(plan["tool"], "read-passage/v1")
        self.assertEqual(plan["skill"], "assess-passage@1.0.0")
        self.assertEqual(plan["skill_sha256"], passage_skill().digest)
        self.assertEqual(body["instructions"], passage_skill().instructions)
        self.assertNotIn(body["instructions"], json.dumps(result))
        self.assertTrue(key == OWNER)
        self.assertFalse(body["store"])
        self.assertEqual(
            json.loads(body["input"]),
            {
                "market": "GB",
                "product": "Harbour mixed pack",
                "captured": "2026-01-01",
                "claim": CLAIM,
                "passage": BODY,
            },
        )
        self.assertNotIn(OWNER, json.dumps(result))
        self.assertNotIn("tools", body)
        result = self.run_check()
        self.assertEqual(result["state"]["reader_comparisons"][result["receipt"]["id"]], "repeat")
        self.assertEqual(len(result["state"]["citation_reviews"]), 1)

    def test_no_live_fallback_or_quote_fabrication(self):
        check = self.run_check("literal")
        self.assertEqual(check["receipt"]["assessment"]["verdict"], "insufficient")
        self.assertEqual(check["receipt"]["plan"]["tool"], "read-passage/v1")
        self.assertNotIn("skill", check["receipt"]["plan"])
        self.assertNotIn("skill_sha256", check["receipt"]["plan"])
        self.post.assert_not_called()
        self.review("supports")
        self.post.return_value["output"][0]["content"][0]["text"] = json.dumps(
            {"reason": "direct", "quote": "invented"}
        )
        result = self.run_check()
        self.assertEqual(result["receipt"]["status"], "failed")
        self.assertNotIn("assessment", result["receipt"])
        self.assertEqual(
            result["state"]["reader_comparisons"][check["receipt"]["id"]], "later_review"
        )
        self.post.assert_called_once()

    def test_modified_reader_requests_fail_once_and_preserve_usage(self):
        original = json.dumps(SCHEMA)

        def complete(model, instructions, evidence, schema, tokens):
            self.assertEqual(json.dumps(schema), original)
            self.assertEqual(evidence["passage"], BODY)
            model.usage.update(requests=1, input_tokens=30, output_tokens=8)
            mutate(evidence, schema)
            return {"reason": "direct", "quote": evidence["passage"]}

        for mutate in (
            lambda evidence, schema: evidence.update(passage="Invented"),
            lambda evidence, schema: evidence.update(extra="Not in the preview"),
            lambda evidence, schema: evidence.update(product=evidence.pop("product")),
            lambda evidence, schema: schema["properties"]["reason"]["enum"].clear(),
            lambda evidence, schema: schema["required"].reverse(),
        ):
            request = self.plan()
            with patch.object(LiveModel, "complete", autospec=True, side_effect=complete) as call:
                result = self.app(BASE + "approve-reader", request)
                receipt = result["receipt"]
                self.assertEqual(receipt["status"], "failed")
                self.assertNotIn("assessment", receipt)
                self.assertEqual(
                    receipt["usage"], {"requests": 1, "input_tokens": 30, "output_tokens": 8}
                )
                self.assertNotIn("Invented", json.dumps(result))
                again = self.app(BASE + "approve-reader", request)
                self.assertTrue(again["duplicate"])
                self.assertEqual(again["receipt"], receipt)
                call.assert_called_once()
            self.assertEqual(json.dumps(SCHEMA), original)
        self.assertEqual(self.run_check()["receipt"]["assessment"]["quote"], BODY)
        self.post.assert_called_once()

    def test_later_model_call_cannot_rewrite_a_saved_citation(self):
        answer = {"reason": "opposite", "quote": BODY}
        with patch.object(LiveModel, "complete", return_value=answer) as call:
            request = self.plan()
            first = self.app(BASE + "approve-reader", request)["receipt"]
            answer.update(reason="direct", quote="invented")
            self.assertEqual(self.run_check()["receipt"]["status"], "failed")
            saved = self.app(BASE + "approve-reader", request)["receipt"]
        self.assertEqual(call.call_count, 2)
        self.assertEqual(first, saved)
        self.assertEqual(saved["assessment"]["quote"], BODY)
        self.assertEqual(saved["assessment"]["verdict"], "contradicts")

    def test_access_lost_during_final_commit_withholds_result_without_retry(self):
        request = self.plan()
        commit = application._commit

        def revoke(project, store, state, revision, check_access):
            commit(project, store, state, revision, check_access)
            if state["citation_checks"][-1]["status"] == "assessed":
                stack.enter_context(patch("assurance_lab.bootstrap.INSTALLED", ()))

        with (
            ExitStack() as stack,
            patch.object(application, "_commit", revoke),
            self.assertRaises(PermissionError),
        ):
            self.app(BASE + "approve-reader", request)
        saved = self.app(BASE + "approve-reader", request)
        self.assertTrue(saved["duplicate"])
        self.assertEqual(saved["receipt"]["status"], "assessed")
        self.post.assert_called_once()

    def test_release_or_rollback_invalidates_previews_and_demo_pins_packaged_reader(self):
        base = passage_skill()
        candidate = Skill(base.name, "1.1.0", base.instructions + " Check scope.")
        current = base
        self.app = local_dispatch(self.root, owner=OWNER, skill_source=lambda: current)
        request = self.plan()
        current = candidate
        with self.assertRaises(ValueError):
            self.app(BASE + "approve-reader", request)
        request = self.plan()
        current = base
        with self.assertRaises(ValueError):
            self.app(BASE + "approve-reader", request)
        self.post.assert_not_called()
        current = candidate
        self.assertEqual(self.run_check()["receipt"]["plan"]["skill_sha256"], candidate.digest)
        self.assertEqual(self.post.call_args.args[2]["instructions"], candidate.instructions)
        self.app = local_dispatch(self.root, demo=True, skill_source=lambda: candidate)
        result = self.app(
            BASE + "approve-reader", self.plan(), credentials=("openai", "Bearer " + GUEST, None)
        )
        self.assertEqual(result["receipt"]["plan"]["skill_sha256"], base.digest)

    def test_rollback_after_pending_commit_closes_receipt_without_dispatch(self):
        base = passage_skill()
        current = Skill(base.name, "1.1.0", base.instructions + " Check scope.")
        self.app = local_dispatch(self.root, owner=OWNER, skill_source=lambda: current)
        request = self.plan()
        commit = application._commit

        def rollback_after_commit(project, store, state, revision, check_access):
            nonlocal current
            commit(project, store, state, revision, check_access)
            if state["citation_checks"][-1]["status"] == "pending":
                current = base

        with patch.object(application, "_commit", rollback_after_commit):
            receipt = self.app(BASE + "approve-reader", request)["receipt"]
        self.post.assert_not_called()
        self.assertEqual(receipt["status"], "discarded")
        self.assertEqual(receipt["usage"]["requests"], 0)
        self.assertIn("finished", receipt)
        self.assertTrue(self.app(BASE + "approve-reader", request)["duplicate"])
        self.assertEqual(self.run_check()["receipt"]["plan"]["skill_sha256"], base.digest)
        self.post.assert_called_once()

    def test_changed_procedure_requires_a_new_preview(self):
        request = self.plan()
        with patch.object(Skill, "digest", "different"), self.assertRaises(ValueError):
            self.app(BASE + "approve-reader", request)
        self.post.assert_not_called()
        self.assertFalse(self.state().get("citation_checks"))

    def test_comparisons_separate_revisions_without_resetting_blind_cutoff(self):
        self.run_check()
        self.review("contradicts")
        result = self.run_check()
        state = result["state"]
        first, second = state["citation_checks"]
        self.assertEqual(comparisons(state)[second["id"]], "repeat")
        original = first["plan"]
        for field in ("tool", "skill", "skill_sha256"):
            with self.subTest(field=field):
                first["plan"] = original | {field: "previous"}
                self.assertEqual(comparisons(state)[second["id"]], "later_review")
        first["plan"] = {
            k: v for k, v in original.items() if k not in {"tool", "skill", "skill_sha256"}
        }
        self.assertEqual(set(comparisons(state).values()), {"later_review"})

    def test_conflicting_judgements_do_not_vote(self):
        self.review("supports")
        self.review("contradicts")
        row = self.run_check()["receipt"]
        self.assertEqual(self.state()["reader_comparisons"][row["id"]], "conflict")

    def test_untrusted_fields_source_scope_and_stale_approvals(self):
        for selection in (
            {"file": "forged"},
            {"claim": "unseen"},
            {"citation": "https://example.org/else"},
            {"verdict": "supports"},
            {"skill": "override"},
            {"tool": "fetch-url"},
            {"plugin_id": "recommendation_fit"},
        ):
            with self.assertRaises(ValueError):
                self.plan(**selection)
        request = self.plan()
        with self.assertRaises(PermissionError):
            self.app("/api/chats/approve-reader", request)
        with patch("assurance_lab.bootstrap.INSTALLED", ()), self.assertRaises(PermissionError):
            self.app(BASE + "approve-reader", request)
        self.review("insufficient")
        with self.assertRaises(ValueError):
            self.app(BASE + "approve-reader", request)
        self.post.assert_not_called()

    def test_demo_uses_only_one_run_credentials(self):
        self.app = local_dispatch(self.root, owner=OWNER, demo=True)
        with self.assertRaises(PermissionError):
            self.run_check()
        result = self.app(
            BASE + "approve-reader", self.plan(), credentials=("openai", "Bearer " + GUEST, None)
        )
        self.assertTrue(self.post.call_args.args[-1] == GUEST)
        self.assertNotIn(GUEST, json.dumps(result))
        self.assertEqual(result["receipt"]["plan"]["funding"], "own_key")

    def test_modified_source_rejected_before_dispatch_and_after_call(self):
        file = self.root / "local/Commerce/files" / (self.selection["file"] + ".txt")
        request = self.plan()
        file.write_text(SOURCE + " Added condition.")
        with self.assertRaises(ValueError):
            self.app(BASE + "approve-reader", request)
        self.post.assert_not_called()

        file.write_text(SOURCE)

        def changed(*a, **kwargs):
            file.write_text(SOURCE + " Added condition.")
            return self.post.return_value

        self.post.side_effect = changed
        request = self.plan()
        with self.assertRaisesRegex(ValueError, "content changed"):
            self.app(BASE + "approve-reader", request)
        file.write_text(SOURCE)
        receipt = self.app(BASE + "approve-reader", request)["receipt"]
        self.post.assert_called_once()
        self.assertEqual(receipt["usage"]["requests"], 1)
        self.assertEqual(receipt["status"], "discarded")
        self.assertNotIn("assessment", receipt)

    def test_strict_response_shape(self):
        for value in (
            None,
            {},
            {"reason": "direct", "quote": ""},
            {"reason": "opposite", "quote": "nothing"},
            {"reason": "new", "quote": BODY},
            {"reason": "direct", "quote": BODY, "override": True},
        ):
            with self.assertRaises(ValueError):
                judge({"passage": BODY}, value)

    def test_preflight_rejects_stale_web_snapshot(self):
        path = self.root / "local/Commerce/files" / (self.selection["file"] + ".txt")
        for old, new in (
            ("2099", "2020"),
            ("GB", "US"),
            ("variant=2", "variant=3"),
            (BODY, "x" * 8001),
        ):
            path.write_text(SOURCE.replace(old, new))
            with self.assertRaises(ValueError):
                self.plan()
        self.post.assert_not_called()

    def test_stale_sources_leave_agreement_counts(self):
        self.review("contradicts")
        row = self.run_check()["receipt"]
        from datetime import UTC, datetime

        with patch("assurance_lab.bootstrap.datetime") as clock:
            clock.now.return_value = datetime(2100, 1, 1, tzinfo=UTC)
            self.assertEqual(self.state()["reader_comparisons"][row["id"]], "historical")


class PackagedSkillTests(unittest.TestCase):
    def test_reject_unexpected_name_authority_or_empty_body(self):
        root = Path(self.enterContext(TemporaryDirectory())) / "assess-passage"
        root.mkdir()
        header = '---\nname: assess-passage\ndescription: Check claims\nmetadata:\n  version: "1.0.0"\n---\n'
        for text in (
            header.replace("assess-passage", "other") + "Read",
            header.replace("metadata:", "allowed-tools: fetch\nmetadata:") + "Read",
            header + "    ",
        ):
            (root / "SKILL.md").write_text(text, encoding="utf-8")
            with self.assertRaises(ValueError):
                packaged_skill(root)


class RecordedTrialTests(unittest.TestCase):
    def test_recorded_challenges_keep_the_exact_reader_request_and_assessment(self):
        instructions = passage_skill().instructions
        cases = {c["id"]: c["input"] for c in challenge_cases()}
        rows = read_recording("challenges")["recorded"]["report"]["rows"]
        reader = Mock()
        read = model_reader(reader, instructions)
        for row in rows:
            case = cases[row["id"]]
            answer = row["result"]["assessment"]
            reader.complete.return_value = {k: answer[k] for k in ("reason", "quote")}
            result = read(case | {"expected": "hidden", "url": "private"})
            self.assertEqual(result, row["result"])
            # Source records vary in field order. The original reader always projected this order.
            expected = {k: case[k] for k in ("product", "market", "captured", "claim", "passage")}
            self.assertEqual(
                json.dumps(reader.complete.call_args.args),
                json.dumps([instructions, expected, SCHEMA, 600]),
            )
        self.assertEqual(reader.complete.call_count, len(rows))

    def test_frozen_trial_matches_inputs_labels_and_quotes(self):
        from assurance_lab.commerce.domain.validator import literal
        from tests.reader_cases import CASES

        rows = json.loads(
            (Path(__file__).resolve().parents[1] / "web/src/reader-run.json").read_text()
        )
        for pair, row in zip(CASES, rows, strict=True):
            self.assertEqual(
                pair, tuple(row[k] for k in ("case", "product", "claim", "passage", "expected"))
            )
            self.assertEqual(row["literal"], literal(row)["verdict"])
            self.assertEqual(
                row["assessment"],
                judge(row, {k: row["assessment"][k] for k in ("quote", "reason")}),
            )
        self.assertEqual(sum(row["usage"]["requests"] for row in rows), 12)
        self.assertEqual(sum(row["assessment"]["verdict"] == row["expected"] for row in rows), 11)
        self.assertEqual(sum(row["literal"] == row["expected"] for row in rows), 6)

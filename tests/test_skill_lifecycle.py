"""Release and replay failures, without GEPA, model credentials or live traffic."""

import json
import sqlite3
import unittest
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import (
    active_passage_skill,
    live_passage_study,
    passage_protocol,
    passage_release,
    passage_skill,
    replay_passage_study,
    run_passage_study,
)
from assurance_lab.commerce.domain.reader_study import cases
from assurance_lab.commerce.domain.validator import judge
from assurance_lab.governance.adapters.ledger import journal
from assurance_lab.governance.application import replay
from assurance_lab.governance.domain import breaches, decision, digest, metrics, validate_cases
from assurance_lab.harness.adapters.live import MODEL, LiveModel

ROOT = Path(__file__).resolve().parents[1]


def load_report():
    return json.loads((ROOT / "web/src/skill-run.json").read_text())["report"]


def fake_search(evaluate, train, validation, seed, reflect):
    # The fixture proposes a revision but never sees the final evaluation panel.
    assert set(train + validation).isdisjoint(c["id"] for c in cases()["holdout"])
    evaluate(seed, train[0])
    evaluate(seed, train[0])
    rule = reflect("Check every part independently.")
    return {"policy": rule}


class FakeTerra:
    """Simulate a cheaper, qualifying candidate solely for state transition tests."""

    def __init__(self):
        self.usage = {"requests": 0, "input_tokens": 0, "output_tokens": 0}
        self.served_models = {passage_protocol()["model"]}
        self.inputs = []

    def complete(self, system, data, schema, tokens):
        self.last_served_model = MODEL
        self.inputs.append(data)
        self.usage["requests"] += 1
        self.usage["input_tokens"] += 100 if system.endswith("Check all parts.") else 200
        self.usage["output_tokens"] += 30
        if "training" in data:
            return {"instruction": "Check all parts."}
        label = next(
            c["expected"] for group in cases().values() for c in group if c["input"] == data
        )
        reason = {"supports": "direct", "contradicts": "opposite", "insufficient": "missing"}[label]
        return {"reason": reason, "quote": "" if reason == "missing" else data["passage"]}


class StudyTests(unittest.TestCase):
    def test_real_replay_reconstructs_frozen_selection_and_hold(self):
        summary = replay_passage_study()
        self.assertEqual(
            summary["study_id"], "7f3e18facc2c0ac5f72946c26c9588ff4bcefcc8a6ce3caf9f3ba01de1f638bb"
        )
        self.assertEqual((summary["requests"], summary["tokens"]), (59, 20618))
        self.assertEqual(summary["candidate"], "gepa-2")
        self.assertEqual(summary["gate"]["blockers"], ["no accuracy gain or material token saving"])
        self.assertEqual(summary["gate"]["candidate"]["correct"], 12)

    def test_replay_rejects_substitution_and_missing_rows(self):
        def verify(report):
            replay(report, cases(), passage_protocol(), judge)

        for field, value in [
            ("winner", "manual"),
            ("corpus", "other"),
            ("requests", 61),
            ("gate", {}),
            ("limits", {}),
            ("binding", {}),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(load_report() | {field: value})
        report = load_report()
        report["instructions"]["gepa-2"] += "Changed"
        with self.assertRaises(ValueError):
            verify(report)
        report = load_report()
        report["rows"][0]["quote"] = "invented"
        with self.assertRaises(ValueError):
            verify(report)
        report = load_report()
        report["rows"].pop()
        with self.assertRaises(ValueError):
            verify(report)
        report = load_report()
        a, b = report["rows"][0], report["rows"][-1]
        a["request"], b["request"] = b["request"], a["request"]
        with self.assertRaises(ValueError):
            verify(report)

    def test_replay_rejects_reads_before_their_proposal(self):
        report = load_report()
        proposal = report["reflections"][1]
        read = next(row for row in report["rows"] if row["request"] == 35)
        proposal["request"], read["request"] = read["request"], proposal["request"]
        with self.assertRaisesRegex(ValueError, "proposal"):
            replay(report, cases(), passage_protocol(), judge)

    def test_duplicate_proposal_keeps_the_first_introduction(self):
        def repeat(evaluate, train, validation, seed, reflect):
            candidate = reflect("Check scope.")
            evaluate(candidate, train[0])
            return {"policy": reflect("Check scope again.")}

        report = run_passage_study(FakeTerra(), Mock(), optimise=repeat)
        self.assertEqual([p["proposal"] for p in report["reflections"]], ["gepa-1", "gepa-1"])
        replay(report, cases(), passage_protocol(), judge)

    def test_replay_rejects_early_holdout_read_by_another_candidate(self):
        report = load_report()
        for row in report["rows"] + report["reflections"]:
            if row["request"] >= 7:
                row["request"] += 1
        report["rows"].append(report["rows"][-1] | {"request": 7, "arm": "manual"})
        report["requests"] += 1
        self.assertEqual(report["requests"], report["budget"])
        with self.assertRaisesRegex(ValueError, "Holdout"):
            replay(report, cases(), passage_protocol(), judge)

    def test_replay_checks_holdout_arm_and_case_order_by_request_number(self):
        for offset in (1, 3):
            report = load_report()
            first, other = report["rows"][-24], report["rows"][-24 + offset]
            first["request"], other["request"] = other["request"], first["request"]
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "Holdout"):
                replay(report, cases(), passage_protocol(), judge)

    def test_disjoint_balanced_panels(self):
        for field in ("product", "claim", "passage"):
            groups = cases()
            groups["holdout"][0]["input"][field] = groups["train"][0]["input"][field].upper()
            with self.assertRaises(ValueError):
                validate_cases(groups)
        groups = cases()
        groups["holdout"].pop()
        with self.assertRaises(ValueError):
            validate_cases(groups)

    def test_undefined_rates_abstention_harm_and_paired_regression(self):
        panel = cases()["holdout"]
        good = [
            {
                "id": c["id"],
                "prediction": c["expected"],
                "ms": 6000,
                "input_tokens": 700,
                "output_tokens": 100,
            }
            for c in panel
        ]
        dev = metrics(panel, good)
        self.assertFalse(breaches(dev))
        abstain = [row | {"prediction": "insufficient"} for row in good]
        score = metrics(panel, abstain)
        self.assertIsNone(score["supports"]["precision"])
        self.assertEqual(score["supports"]["recall"], 0)
        self.assertIn("coverage", breaches(score))
        candidate = deepcopy(good)
        candidate[0].update(prediction="supports", ms=6001, input_tokens=701)
        gate = decision(panel, good, candidate, dev)
        self.assertEqual(gate["candidate"]["unsafe"], 1)
        for reason in ("regression: bundle", "supports precision", "p95_ms", "mean_tokens"):
            self.assertIn(reason, gate["blockers"])
        candidate[0].update(prediction="failed")
        self.assertIn(
            "unsafe or failed decision", decision(panel, good, candidate, dev)["blockers"]
        )
        candidate[0].update(input_tokens=0)
        with self.assertRaises(ValueError):
            metrics(panel, candidate)

    def test_missing_optional_optimiser_never_reserves_a_study(self):
        record = Mock()
        model = FakeTerra()
        with (
            patch.dict("sys.modules", {"gepa.optimize_anything": None}),
            self.assertRaisesRegex(ValueError, "optional memory extra"),
        ):
            run_passage_study(model, record)
        record.assert_not_called()
        self.assertEqual(model.inputs, [])

    def test_hidden_case_and_budget_cannot_be_overridden_by_optimiser(self):
        model = FakeTerra()

        def invalid(evaluate, train, validation, seed, reflect):
            evaluate(seed, "bundle")

        with self.assertRaises(ValueError):
            run_passage_study(model, Mock(), optimise=invalid)
        self.assertEqual(model.inputs, [])
        with (
            patch("assurance_lab.governance.application.BUDGET", 2),
            self.assertRaises(RuntimeError),
        ):
            run_passage_study(model, Mock(), optimise=fake_search)
        self.assertEqual(len(model.inputs), 2)

    def test_repeated_example_is_cached_and_only_one_frozen_candidate_sees_holdout(self):
        events = []
        model = FakeTerra()
        report = run_passage_study(model, lambda k, v: events.append((k, v)), optimise=fake_search)
        self.assertEqual(len(model.inputs), 1 + 1 + 3 * 6 + 24)
        for data in model.inputs:
            if "training" not in data:
                self.assertEqual(set(data), {"product", "market", "captured", "claim", "passage"})
        frozen = next(i for i, (k, _) in enumerate(events) if k == "frozen")
        hidden = {c["id"] for c in cases()["holdout"]}
        self.assertFalse(any(row.get("id") in hidden for _, row in events[:frozen]))
        self.assertEqual(
            {row["arm"] for _, row in events[frozen + 1 :]}, {"baseline", report["winner"]}
        )


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.db = Path(self.enterContext(TemporaryDirectory())) / "journal.sqlite"
        self.record = journal(self.db)
        # Exercise candidate release in a temporary lab before its panel is published.
        self.public = self.enterContext(
            patch(
                "assurance_lab.commerce.domain.reader_study.published_material", return_value=set()
            )
        )

    def run_study(self, model=None):
        result = run_passage_study(model or FakeTerra(), self.record, optimise=fake_search)
        self.record("evaluated", result)
        self.review_args = {
            "study_id": digest(result),
            "reviewer": "Taylor",
            "reason": "Reviewed paired cases",
        }
        return result

    def status(self):
        return passage_release("status", path=self.db)

    def act(self, action, **changes):
        return passage_release(action, path=self.db, **(self.review_args | changes))

    def test_approval_binds_whole_study_and_rollback_preserves_history(self):
        self.assertEqual(self.status()["state"], "unstarted")
        report = self.run_study()
        self.assertEqual(self.status()["state"], "eligible for review")
        self.assertEqual(active_passage_skill(self.db), passage_skill())
        for changed in ({"study_id": "stale"}, {"reviewer": " "}, {"reason": None}):
            with self.assertRaises(ValueError):
                self.act("approve", **changed)
        with self.assertRaises(ValueError):
            self.act("rollback")
        self.act("approve")
        active = active_passage_skill(self.db)
        self.assertEqual(active.version, "1.1.0")
        self.assertEqual(active.digest, report["digests"][report["winner"]])
        # Publishing a completed panel must never strand an active revision.
        self.public.return_value = {cases()["holdout"][0]["input"]["claim"]}
        self.assertEqual(self.act("rollback")["state"], "rolled back")
        self.assertEqual(active_passage_skill(self.db), passage_skill())
        self.assertEqual(len(self.status()["history"]), 2)
        for action in ("approve", "rollback"):
            with self.assertRaises(ValueError):
                self.act(action)

    def test_one_exposed_item_blocks_a_passing_replication(self):
        self.run_study()
        self.public.return_value = {cases()["holdout"][2]["input"]["claim"].upper()}
        self.assertIn("previously exposed holdout", self.status()["gate"]["blockers"])
        with self.assertRaises(ValueError):
            self.act("approve")

    def test_reusing_a_public_challenge_blocks_a_fresh_holdout(self):
        self.run_study()
        exposed = cases()["holdout"][2]
        with patch("assurance_lab.bootstrap.challenge_cases", return_value=[exposed]):
            self.assertIn("previously exposed holdout", self.status()["gate"]["blockers"])
            with self.assertRaises(ValueError):
                self.act("approve")

    def test_two_approvals_only_one_transition(self):
        self.run_study()

        def attempt(_):
            try:
                return self.act("approve")["state"]
            except ValueError:
                return "refused"

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(attempt, range(2)), ["active", "refused"])
        self.assertEqual(len(self.status()["history"]), 1)

    def test_interruption_cannot_retry_or_publish(self):
        model = FakeTerra()
        model.complete = Mock(side_effect=OSError("lost response"))
        with self.assertRaises(RuntimeError):
            self.run_study(model)
        self.assertEqual(self.status(), {"state": "incomplete", "reserved": 1})
        with self.assertRaises(ValueError):
            self.run_study(model)
        model.complete.assert_called_once()
        with self.assertRaises(ValueError):
            passage_release("approve", path=self.db)
        self.assertEqual(active_passage_skill(self.db), passage_skill())

    def test_invalid_response_stops_at_reservation_and_preserves_reader(self):
        def response(answer):
            return {
                "model": MODEL,
                "usage": {"input_tokens": 100, "output_tokens": 30},
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": json.dumps(answer)}],
                    }
                ],
            }

        training = response({"reason": "missing", "quote": ""})
        reflection = response({"instruction": "Check all parts."})
        for i, responses in enumerate(
            (
                [{k: v for k, v in training.items() if k != "usage"}],
                [training, reflection | {"usage": {"input_tokens": 100}}],
                [training, reflection | {"usage": {"input_tokens": 0, "output_tokens": 30}}],
                [training, reflection | {"usage": {"input_tokens": 100, "output_tokens": -1}}],
                [training, reflection | {"usage": {"input_tokens": True, "output_tokens": 30}}],
                [training, {k: v for k, v in reflection.items() if k != "model"}],
                [training, reflection | {"model": "unexpected"}],
            )
        ):
            self.db = self.db.with_name(f"study-{i}.sqlite")
            self.record = journal(self.db)
            model = LiveModel("openai", "sk-" + "x" * 32)
            with (
                self.subTest(i=i),
                patch("assurance_lab.harness.adapters.live.post", side_effect=responses) as post,
            ):
                with self.assertRaises(RuntimeError):
                    self.run_study(model)
                self.assertEqual(post.call_count, len(responses))
                self.assertEqual(self.status(), {"state": "incomplete", "reserved": len(responses)})
                self.assertEqual(active_passage_skill(self.db), passage_skill())

    def test_live_study_verifies_report_before_recording_evaluation(self):
        report = load_report()
        report["gate"] = {}
        with (
            patch("assurance_lab.bootstrap.passage_ledger", return_value=self.db),
            patch(
                "assurance_lab.harness.adapters.live.development_key", return_value="sk-" + "x" * 32
            ),
            patch("assurance_lab.bootstrap.run_passage_study", return_value=report),
            self.assertRaisesRegex(ValueError, "Release decision"),
        ):
            live_passage_study("org-test")
        self.assertEqual(self.status()["state"], "unstarted")

    def test_hold_cannot_be_approved(self):
        model = FakeTerra()
        original = model.complete

        def same_cost(*args):
            result = original(*args)
            model.usage["input_tokens"] = 200 * model.usage["requests"]
            return result

        model.complete = same_cost
        self.run_study(model)
        self.assertEqual(self.status()["state"], "hold")
        with self.assertRaises(ValueError):
            self.act("approve")
        self.assertEqual(active_passage_skill(self.db), passage_skill())

    def test_missing_freeze_prevents_release(self):
        self.run_study()
        with sqlite3.connect(self.db) as db:
            db.execute("DELETE FROM events WHERE kind='frozen'")
        with self.assertRaises(ValueError):
            self.act("approve")

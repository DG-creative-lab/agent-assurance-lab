"""Exercise evidence visibility, authority and resource use on the frozen discovery protocol."""

import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from assurance_lab.bootstrap import study_recording
from assurance_lab.commerce.application import discovery as app
from assurance_lab.commerce.domain import discovery as policy
from assurance_lab.evaluation.adapters.archive import read_recording
from assurance_lab.governance.adapters.ledger import journal


def decision(action="hold", source="", refs=()):
    return {"action": action, "source": source, "basis": "scope", "citations": list(refs)}


class DiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.data = read_recording("discovery")["data"]
        _, self.task, self.library = next(policy.schedule(self.data))

    def test_scope_date_navigation_and_duplicate_filters(self):
        first = self.data["documents"][0]
        second = self.data["documents"][1]
        excluded = [
            {**second, "market": "US"},
            {**second, "date": "2026-01-01"},
            {**second, "url": "https://staging.shop.example/a"},
            {**second, "url": "https://www.google.com/search?q=price"},
            {**second, "text": "  " + first["text"] + "  "},
            {**first, "text": "Other text", "url": first["url"] + "?utm_campaign=copy"},
            {**second, "text": "x" * 8001},
        ]
        self.assertEqual(policy.catalogue([first, *excluded], "UK", "2025-12-03"), [first])
        self.assertNotIn("ps26", {d["id"] for d in self.library.values()})

    def test_no_future_notes_gold_labels_or_urls_at_the_boundary(self):
        seen = []

        def decide(step, state):
            seen.append(state)
            return decision("open", "S01") if not step else decision()

        app.investigate(self.task, self.library, decide, lambda: None)
        self.assertEqual(seen[0]["opened"], {})
        self.assertEqual(seen[1]["opened"], {"S01": self.library["S01"]["text"]})
        for state in seen:
            self.assertEqual(
                set(state), {"market", "as_of", "question", "catalogue", "opened", "remaining"}
            )
            for card in state["catalogue"].values():
                self.assertEqual(set(card), {"title", "publisher", "date", "kind"})
        altered = {**self.task, "anchors": {}, "expected": "support"}
        self.assertEqual(policy.view(altered, self.library, []), seen[0])

    def test_revocation_and_invalid_read_stop_before_next_request(self):
        reader = Mock(return_value=decision("open", "S01"))
        access = Mock(side_effect=[None, PermissionError()])
        with self.assertRaises(PermissionError):
            app.investigate(self.task, self.library, reader, access)
        reader.assert_called_once()
        reader = Mock(return_value=None)
        self.assertEqual(app.investigate(self.task, self.library, reader, lambda: None), ([], None))
        reader.assert_called_once()

    def test_no_duplicate_open_unlisted_target_third_open_or_unanchored_answer(self):
        state = policy.view(self.task, self.library, ["S01"])
        cite = {"source": "S01", "quote": self.library["S01"]["text"]}
        policy.check(state, decision("support", refs=[cite]))
        for invalid in [
            decision("open", "S01"),
            decision("open", "https://other.example"),
            decision("support"),
            decision("support", refs=[cite, cite]),
            decision("hold", refs=[{**cite, "source": "S02"}]),
            decision("contradict", refs=[{**cite, "quote": "invented"}]),
        ]:
            with self.assertRaises(ValueError):
                policy.check(state, invalid)
        with self.assertRaises(ValueError):
            policy.check(
                policy.view(self.task, self.library, ["S01", "S02"]), decision("open", "S03")
            )

    def test_maximum_workload_and_journal_refuse_duplicate_funding(self):
        reader = Mock()
        reader.name = app.MODEL

        def choose(prompt, state, schema, tokens):
            return (
                decision("open", f"S0{len(state['opened']) + 1}")
                if state["remaining"]
                else decision()
            )

        reader.complete.side_effect = choose
        with TemporaryDirectory() as directory:
            record = journal(Path(directory) / "study.sqlite")

            def run():
                return app.run(
                    self.data,
                    reader,
                    lambda f: (f(), {"ms": 3, "input_tokens": 1, "output_tokens": 1}),
                    record,
                )

            self.assertEqual(len(run()["calls"]), 60)
            with self.assertRaises(ValueError):
                run()
            self.assertEqual(reader.complete.call_count, 60)

    def test_correct_label_cannot_hide_an_incomplete_search(self):
        task = next(t for t in self.data["tasks"] if t["id"] == "drive")
        key = next(k for k, d in self.library.items() if d["id"] == "ps23")
        result = decision("support", refs=[{"source": key, "quote": "UK recommended prices"}])
        outcome = policy.assess(task, self.library, [key], result)
        self.assertTrue(outcome["correct"])
        self.assertTrue(outcome["early"])
        self.assertFalse(outcome["grounded"])
        self.assertEqual(outcome["missing"], ["ps25"])
        self.assertEqual(set(outcome["gaps"]), {"ps23", "ps25"})

    def test_mismatched_and_truncated_histories_are_rejected(self):
        for mutation in ("after", "usage", "input", "short", "extra"):
            report = read_recording("discovery-reads")["report"]
            calls = report["calls"]
            if mutation == "short":
                calls.pop()
            elif mutation == "extra":
                calls.append(calls[-1])
            elif mutation == "usage":
                calls[0]["ms"] = False
            elif mutation == "after":
                calls[0]["step"] = 1
            else:
                calls[1]["input"] = "wrong"
            with self.assertRaises(ValueError):
                app.replay(self.data, report)
            with (
                patch.object(app, "RECORDING", policy.fingerprint(report)),
                self.assertRaises(ValueError),
            ):
                app.replay(self.data, report)
        self.data["documents"][0]["text"] = "changed"
        with self.assertRaises(ValueError):
            list(policy.schedule(self.data))

    def test_offline_replay_compares_source_selection_separately_from_action(self):
        with patch(
            "assurance_lab.harness.adapters.live.LiveModel.complete", side_effect=AssertionError
        ):
            result = study_recording("discovery")["study"]
        self.assertEqual(result["release"], "hold")
        self.assertEqual(result["first_changes"], [])
        self.assertEqual(result["action_changes"], ["process"])
        for i, score in enumerate(result["scores"]):
            self.assertEqual(
                (score["complete"], score["grounded"], score["top_two"]), (10, 9 + i, 8)
            )
            self.assertEqual((score["single"], score["opens"], score["calls"]), (8, 12, 22))
        for j in result["journeys"]:
            first, second = j["runs"]
            self.assertEqual(first["catalogue"], second["catalogue"][::-1])
            self.assertEqual(first["chosen"], second["chosen"])
            self.assertFalse(first["gaps"] or second["gaps"])

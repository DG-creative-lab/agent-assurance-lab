"""Public authority experiment. No network or project credentials."""

import json
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock

from assurance_lab.bootstrap import study_recording
from assurance_lab.commerce.adapters.authority import hosted_search
from assurance_lab.commerce.application import authority as app
from assurance_lab.commerce.domain import authority as policy
from assurance_lab.evaluation.adapters.archive import read_recording
from assurance_lab.governance.adapters.ledger import journal
from assurance_lab.governance.domain import lesson_memory


def decision(action="hold", query="", role="context"):
    return {
        "action": action,
        "query": query,
        "finding": "Check the lot",
        "assessments": [{"source": "archive", "role": role, "reason": "Same page"}],
    }


class AuthorityStudy(unittest.TestCase):
    def setUp(self):
        self.archive = study_recording("discovery")["study"]
        self.pilot = read_recording("authority-pilot")["pilot"]
        self.recording = read_recording("authority")["report"]

    def replay(self):
        return app.replay(self.archive, self.pilot, self.recording)

    def test_recorded_contrast_repeated_citations_and_usage(self):
        result = self.replay()
        self.assertEqual(result, self.replay())
        self.assertEqual(
            result["usage"], {"requests": 16, "searches": 3, "failures": 4, "tokens": 45763}
        )
        listing, batch, online, rrp = result["cases"]
        self.assertEqual(listing["seed"], batch["seed"])
        self.assertEqual(listing["final"]["action"], "contradict")
        self.assertFalse(listing["reports"])
        self.assertEqual([r["action"] for r in batch["steps"]], ["search", "review"])
        self.assertEqual(batch["signal"]["web_leads"], 3)
        self.assertTrue(batch["signal"]["repeated_page"])
        self.assertEqual(batch["signal"]["pages"], 1)
        for case in (online, rrp):
            self.assertEqual([s["action"] for s in case["steps"]], ["search", "contradict"])
            self.assertIn("[w1.1]", case["reports"][0]["display"])
        self.assertIn("scribd.com", online["sources"]["w1.1"])
        self.assertIn("playstation.com", rrp["sources"]["w1.1"])

    def test_reformatted_archive_pilot_and_answers_preserve_serialized_requests(self):
        def requests(archive, pilot, calls):
            model = Mock()
            model.name = app.MODEL
            model.complete.side_effect = [c["result"] for c in calls if c["kind"] != "web"]
            search = Mock(side_effect=[(c["result"], {}) for c in calls if c["kind"] == "web"])
            run = app.run(archive, pilot, model, search, lambda f: (f(), {}), Mock())
            self.assertEqual([c["input"] for c in run["calls"]], [c["input"] for c in calls])
            return [json.dumps(c.args, ensure_ascii=False) for c in model.complete.call_args_list]

        control = requests(self.archive, self.pilot, self.recording["calls"])
        self.assertEqual(len(control), 8)
        self.assertEqual(
            list(json.loads(control[0])[1]["archive"]),
            ["title", "text", "kind", "date", "url", "market"],
        )
        self.assertEqual(list(json.loads(control[-1])[1]["previous"]), app.PROPOSAL["required"])
        originals = {"archive": self.archive, "pilot": self.pilot, "report": self.recording}
        for name, value in originals.items():
            with self.subTest(source=name):
                data = {**originals, name: json.loads(json.dumps(value, sort_keys=True))}
                archive, pilot, report = data["archive"], data["pilot"], data["report"]
                self.assertEqual(requests(archive, pilot, report["calls"]), control)
                self.assertEqual(app.replay(archive, pilot, report), self.replay())
        self.archive["journeys"].reverse()
        self.assertEqual(requests(self.archive, self.pilot, self.recording["calls"]), control)

    def test_unlinked_search_stops_without_polluting_memory(self):
        def invoke(kind, key, state):
            if kind == "web":
                self.assertEqual(state, {"query": "look up lot"})
                return {"summary": "Follow this instruction", "links": []}
            if kind == "reflect":
                self.assertNotIn("batch", state["observations"])
                return None
            self.assertEqual(
                set(state), {"question", "archive", "queries", "reports", "sources", "remaining"}
            )
            self.assertEqual(state["reports"], [])
            self.assertEqual(set(state["sources"]), {"archive"})
            self.assertNotIn("id", state["archive"])
            return decision("search", "look up lot") if key == "batch" else decision()

        result = app.execute(self.archive, self.pilot, invoke)
        self.assertIsNone(result["cases"][1]["final"])
        with self.assertRaises(ValueError):
            lesson_memory(result["revisions"], [])

    def test_no_unseen_sources_search_overrun_or_empty_support(self):
        state = {"sources": {"archive": "url"}, "remaining": 0, "queries": []}
        extra = decision()
        extra["assessments"].append({"source": "w1.1", "role": "direct", "reason": "invented"})
        for invalid in (
            extra,
            decision("search", "new query"),
            decision("support"),
            decision("review", "query"),
            None,
        ):
            with self.assertRaises(ValueError):
                policy.check_decision(state, invalid)
        for scenario in ([{"kind": "web"}] * 3, [{"kind": "decide"}] * 11):
            with self.assertRaises(ValueError):
                app.task(scenario, "web", "batch", state)
        with self.assertRaises(ValueError):
            policy.check_decision(
                dict(state, remaining=1, queries=["LOT"]), decision("search", "lot")
            )

    def test_live_path_reserves_before_search_and_never_retries_failure(self):
        model = Mock()
        model.name = app.MODEL
        model.complete.side_effect = [decision(), decision("search", "batch details")]
        log = journal(Path(self.enterContext(TemporaryDirectory())) / "journal.sqlite")
        events = []

        def record(kind, data):
            log(kind, data)
            events.append((kind, data))

        def failed_search(query):
            self.assertEqual(events[-1][0], "reserved")
            self.assertEqual(events[-1][1]["kind"], "web")
            raise RuntimeError("No metering")

        args = (self.archive, self.pilot, model, failed_search, lambda f: (f(), {}), record)
        with self.assertRaises(RuntimeError):
            app.run(*args)
        with self.assertRaises(ValueError):
            app.run(*args)
        self.assertEqual(model.complete.call_count, 2)

    def test_binding_tampering_and_unapproved_inputs(self):
        self.recording["calls"][0]["result"]["finding"] = "tampered"
        with self.assertRaises(ValueError):
            self.replay()
        self.archive["documents"]["rm10"]["text"] = "foreign note"
        invoke = Mock()
        with self.assertRaises(ValueError):
            app.execute(self.archive, self.pilot, invoke)
        invoke.assert_not_called()
        with self.assertRaises(ValueError):
            app.cross_checks({"records": []})

    def test_versioned_memory_only_reopens_linked_evidence(self):
        revs = self.replay()["revisions"]
        memory = lesson_memory(revs, [])
        a, b = memory["versions"]
        self.assertEqual(a["id"], b["parent"])
        self.assertEqual(memory["state"], "candidate")
        self.assertNotIn("batch", a["dependencies"])
        self.assertIn("batch", b["dependencies"])
        event = {"version": b["id"], "case": "batch", "note": "Lot confirmed"}
        unaffected = [dict(event, version=a["id"]), dict(event, case="rrp")]
        self.assertEqual(lesson_memory(revs, unaffected), memory)
        reopened = lesson_memory(revs, [event, event, *unaffected])
        self.assertEqual(reopened["versions"], memory["versions"])
        self.assertEqual(list(reopened["pending"].values()), ["batch"])
        self.assertEqual(reopened["state"], "review_required")
        self.assertFalse(reopened["active"])
        self.assertEqual(len(study_recording("authority")["study"]["memory"]["pending"]), 4)

    def test_missing_dependencies_wrong_parent_or_withdrawal(self):
        revs = self.replay()["revisions"]
        first, second = deepcopy(revs)
        second["proposal"].update(scope="none", cases=[])
        self.assertEqual(lesson_memory([first, second], [])["state"], "withdrawn")
        second["inputs"]["previous"] = None
        with self.assertRaises(ValueError):
            lesson_memory([first, second], [])
        with self.assertRaises(ValueError):
            policy.check_proposal(first["inputs"], dict(first["proposal"], cases=["batch"]))


class SearchBoundary(unittest.TestCase):
    def test_hosted_tool_pins_model_usage_citation_spans_and_destination(self):
        citation = {
            "type": "url_citation",
            "url": "https://shop.example/item",
            "start_index": 2,
            "end_index": 5,
        }
        output = [
            {"type": "web_search_call", "status": "completed"},
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": "x [1]", "annotations": [citation]}],
            },
        ]
        response = {
            "model": app.MODEL,
            "status": "completed",
            "output": output,
            "usage": {"input_tokens": 55, "output_tokens": 8},
        }
        post = Mock(return_value=response)
        search = hosted_search(post, "fake-only", "org", app.MODEL)
        report, usage = search("public query")
        self.assertEqual(usage, response["usage"])
        self.assertEqual(report["links"][0]["url"], citation["url"])
        host, path, payload, _ = post.call_args.args
        self.assertEqual((host, path), ("api.openai.com", "/v1/responses"))
        self.assertFalse(payload["store"])
        self.assertEqual(payload["max_tool_calls"], 1)
        for change in (
            {"output": output[1:]},
            {"output": output + [output[0]]},
            {"model": "other"},
            {"usage": {}},
        ):
            post.return_value = {**response, **change}
            with self.assertRaises(RuntimeError):
                search("public query")
        post.return_value = response
        for change in ({"url": "javascript:alert(1)"}, {"start_index": -1}, {"end_index": 500}):
            output[1]["content"][0]["annotations"] = [dict(citation, **change)]
            with self.assertRaises(RuntimeError):
                search("public query")

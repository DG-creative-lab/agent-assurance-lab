"""Protect the panel, scoring units, variant boundary and recorded operator results."""

import json
import unittest
from unittest.mock import patch

from tests.source_benchmark import ROOT, benchmark, discovery_candidate, panels, roster, score


class SourceBenchmarkTests(unittest.TestCase):
    def test_offline_project_replay_matches_recording(self):
        with patch("socket.socket.connect", side_effect=AssertionError("No network")):
            report, times = benchmark()
        self.assertEqual(report, json.loads((ROOT / "source-benchmark.json").read_text()))
        self.assertEqual(len(times), 14)
        self.assertEqual(report["answers"], 65)
        self.assertEqual(report["target_answers"], 48)
        self.assertEqual(report["baseline"]["score"]["missed"], 49)
        self.assertEqual(report["candidate"]["score"]["tp"], 69)
        self.assertEqual(report["candidate"]["score"]["extra"], 0)
        self.assertEqual(report["revisions"]["duplicates"], 12)
        self.assertEqual(report["revisions"]["score"]["precision"], 0.5)

    def test_variant_and_tracking_links_do_not_expand_the_denominator(self):
        pages, _ = panels()
        captures, targets = roster(pages)
        self.assertEqual(sum(len(c["citations"]) for c in captures.values()), 73)
        self.assertEqual(sum(map(len, targets.values())), 69)
        # Two references to the same range. Only one case-page alert is due.
        self.assertEqual(len(captures["ai_mode-8-2"]["citations"]), 2)
        self.assertIn("ai_mode-8-2", targets["range"])
        self.assertNotIn("terra-6-2", targets["trio"])
        self.assertIn("overview-10-1", targets["trio"])  # generic plus variant

    def test_discovery_candidate_preserves_unknown_parameters_and_specific_variants(self):
        url = "https://example.org/shop"
        for query in ("googsrc=ai-uk", "googsrc=ai-uk&srsltid=sample"):
            self.assertEqual(discovery_candidate(url + "?" + query), url)
            for extra in ("country=US", "currency=USD", "variant=4", "plan=yes", "googsrc=another"):
                link = url + "?" + query + "&" + extra
                self.assertEqual(discovery_candidate(link), link)
        for query in ("googsrc=ai-us", "srsltid=foo", "variant=1&googsrc=ai-uk"):
            self.assertEqual(discovery_candidate(url + "?" + query), url + "?" + query)

    def test_false_positives_and_empty_outputs_are_scored(self):
        self.assertEqual(score({"a", "b"}, {"a", "c"})["precision"], 0.5)
        self.assertIsNone(score({"a"}, set())["precision"])
        self.assertIsNone(score(set(), {"a"})["recall"])

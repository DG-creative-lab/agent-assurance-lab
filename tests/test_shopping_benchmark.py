"""No network access. Protect comparable sampling and the published pilot denominators."""

import csv
import unittest
from itertools import product
from pathlib import Path

from assurance_lab.commerce.domain.probes import plan_probe
from assurance_lab.harness.adapters.live import MODEL
from tests.shopping_benchmark import CHANNELS, QUESTIONS, fields, schedule


class ShoppingBenchmarkTests(unittest.TestCase):
    def test_two_matched_rounds_without_inserting_target(self):
        slots = list(schedule())
        self.assertCountEqual(slots, product(range(1, 11), (1, 2), CHANNELS))
        self.assertEqual(len(set(QUESTIONS)), 10)
        self.assertEqual(slots, list(schedule()))
        for number, _, channel in slots:
            plan = plan_probe(fields(number, channel), openai_model=MODEL)
            if channel == "responses":
                self.assertEqual(plan["model"], "gpt-6.1-terra")
            else:
                self.assertNotIn("model", plan)
            self.assertEqual(plan["question"], QUESTIONS[number - 1])
            self.assertEqual(plan["market"], "GB")
            self.assertEqual(plan["target_in_prompt"], number > 5)

    def test_published_openai_denominator_and_unknown_mentions(self):
        data = Path(__file__).resolve().parents[1] / "docs" / "uk-shopping-responses.csv"
        with data.open(encoding="utf-8") as source:
            rows = list(csv.DictReader(source))
        self.assertCountEqual(
            [(int(r["question_id"]), int(r["repeat"])) for r in rows],
            product(range(1, 11), (1, 2)),
        )
        accepted = [r for r in rows if r["status"] == "observed"]
        self.assertEqual(len(accepted), 9)
        for row in rows:
            self.assertEqual(row["question"], QUESTIONS[int(row["question_id"]) - 1])
            if row["status"] != "observed":
                self.assertEqual((row["mention"], row["links"]), ("", ""))
            else:
                self.assertEqual(row["web_search_calls"], "1")
                self.assertGreater(int(row["links"]), 0)

    def test_all_series_use_same_questions_and_keep_exclusions_unknown(self):
        from tests.shopping_comparison import metrics, paired, read_study

        samples = read_study()
        self.assertEqual(sum(paired(samples).values()), 20)
        self.assertEqual(metrics(samples["mini"])["accepted"], 9)
        for name, series in samples.items():
            report = metrics(series)
            self.assertEqual(report["open"] + report["named"], report["accepted"])
            self.assertEqual(
                report["distinct_questions"] + report["both_rounds"], report["accepted"]
            )
            for (q, _), row in series.items():
                self.assertEqual(row["prompted"], str(q > 5))
                self.assertIn(int(row["requests"]), (1, 2) if name == "overview" else (1,))
                if row["status"] != "observed":
                    self.assertEqual((row["mention"], row["links"]), ("", ""))
                else:
                    self.assertIn(row["mention"], ("True", "False"))
                    if name in {"mini", "terra"}:
                        self.assertEqual(row["web_search_calls"], "1")
                if name == "terra":
                    self.assertEqual(row["model"], "gpt-6.1-terra")
                if name in {"ai_mode", "overview"}:
                    self.assertEqual(row["model"], "")

"""Run discovery through the project boundary and independently check citation eligibility."""

import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from assurance_lab.commerce.domain.quality import check_citation, inspect, snapshots
from assurance_lab.commerce.domain.source_change import POLICY, match_source
from assurance_lab.commerce.domain.sufficiency import prepare
from assurance_lab.projects.domain import lab
from tests.claim_holdout import run
from tests.source_benchmark import DAY, ROOT, Replay, record

URL = "https://example.org/tea"
TRACKED = URL + "?googsrc=ai-uk&srsltid=AB_03-zi"
PAGE = {"product": "Green tea", "text": "Green tea costs £9.", "url": URL, "captured": str(DAY)}
CAPTURE = {"market": "UK", "surface": "Replay", "answer": PAGE["text"], "citations": [TRACKED]}


class DiscoveryTests(unittest.TestCase):
    def test_discovery_does_not_supply_support_or_rewrite_a_citation(self):
        with TemporaryDirectory() as root:
            run = Replay(Path(root), "review", {"hint": CAPTURE})
            status, tasks = run.upload(PAGE)
            self.assertEqual(status, "first")
            run.write("acknowledge-source", **tasks[0])
            changed = {**PAGE, "text": "Green tea is £9."}
            _, latest = run.upload(changed)
            self.assertEqual(run.upload(changed), ("duplicate", latest))
            state = run.store.read(run.project)
            self.assertEqual(state["artefacts"][0]["data"]["capture"], CAPTURE)
            event = state["source_checks"][1]
            self.assertEqual(event["policy"], POLICY)
            self.assertEqual(event["discovery_only"], ["hint"])
            self.assertEqual(event["impacts"], {})
            self.assertEqual(latest, [{"case": "hint", "event": event["id"]}])
            self.assertEqual(lab.history(state)[1]["discovery_only"], ["hint"])
            files = state["files"]
            self.assertEqual(inspect(CAPTURE, snapshots(files, DAY))["sources"][0]["files"], [])
            selection = {"product": PAGE["product"], "claim": PAGE["text"]}
            self.assertFalse(prepare(CAPTURE, files, selection, DAY)["sources"])
            review = {
                "file": files[0]["id"],
                "claim": PAGE["text"],
                "quote": PAGE["text"],
                "citation": TRACKED,
                "verdict": "supports",
            }
            with self.assertRaisesRegex(ValueError, "cited URL"):
                check_citation(CAPTURE, files, review, DAY)
            run.write("acknowledge-source", **latest[0])
            self.assertFalse(lab.pending(run.store.read(run.project), run.monitor.eligible(files)))

    def test_exact_match_wins_in_either_order_and_hints_are_per_case(self):
        clean = URL + "?utm_source=email"
        refs = {
            "one": [TRACKED, clean],
            "two": [clean, TRACKED],
            "three": [TRACKED, TRACKED],
            "four": [URL + "?googsrc=ai-uk#price"],
        }
        cases = {k: {**CAPTURE, "citations": v} for k, v in refs.items()}
        cases["other"] = {**CAPTURE, "market": "US"}
        result = match_source([], {"text": record(PAGE)}, cases, DAY)
        self.assertCountEqual(result["cases"], refs.keys())
        self.assertEqual(result["discovery_only"], ["three", "four"])

    def test_discovery_never_widens_other_tracking_shapes_or_variants(self):
        rejected = (
            [
                TRACKED + "&" + extra
                for extra in [
                    "country=GB",
                    "currency=GBP",
                    "variant=1",
                    "plan=free",
                    "srsltid=x",
                    "googsrc=ai-uk",
                    "utm_source=search",
                ]
            ]
            + [
                URL + "?" + query
                for query in [
                    "googsrc=ai-us",
                    "srsltid=x",
                    "googsrc=ai-uk&srsltid=",
                    "googsrc=ai-uk&srsltid=tag%26variant%3D2",
                    "srsltid=x&googsrc=ai-uk",
                ]
            ]
            + [TRACKED.replace("tea", "teapot"), TRACKED.replace("example.org", "shop.example.org")]
        )
        cases = {str(i): {**CAPTURE, "citations": [url]} for i, url in enumerate(rejected)}
        self.assertEqual(match_source([], {"text": record(PAGE)}, cases, DAY)["cases"], [])
        for url in (URL + "?variant=1", URL + "?currency=GBP", URL + "?custom=x"):
            file = {"text": record({**PAGE, "url": url})}
            self.assertFalse(match_source([], file, {"case": CAPTURE}, DAY)["cases"])
        us = {"text": record(PAGE).replace("Market: GB", "Market: US")}
        self.assertFalse(match_source([], us, {"us": {**CAPTURE, "market": "US"}}, DAY)["cases"])

    def test_held_out_replay_and_deployed_routes_match_the_public_recording(self):
        with patch("socket.socket.connect", side_effect=AssertionError("No network")):
            report = run()
        self.assertEqual(report, json.loads((ROOT / "claim-holdout.json").read_text()))
        original = json.loads((ROOT / "source-benchmark.json").read_text())
        for page, before in zip(
            report["routing"]["pages"], original["baseline"]["pages"], strict=True
        ):
            self.assertEqual(page.pop("hints"), before["misses"])
        self.assertEqual(report["routing"], {"policy": POLICY, **original["candidate"]})
        self.assertEqual(report["overall"]["tp"], 16)
        self.assertEqual(report["overall"]["missed"], 0)
        self.assertEqual(report["styles"]["context"]["extra"], 8)
        self.assertEqual(report["styles"]["compact"]["extra"], 0)
        self.assertEqual(len(report["products"]), 8)
        self.assertEqual(len({p["seller"] for p in report["products"]}), 4)
        for product in report["products"]:
            trials = product["trials"]
            self.assertCountEqual(
                [(r["style"], r["changed"]) for r in trials],
                [(style, changed) for style in ("compact", "context") for changed in (False, True)],
            )

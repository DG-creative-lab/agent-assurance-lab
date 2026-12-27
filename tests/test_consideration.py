"""Decision invariants independent of the summary and ordered synthetic fixtures."""

import itertools
import json
import unittest
from unittest.mock import patch

from assurance_lab.bootstrap import commerce_dispatch
from assurance_lab.commerce.application.consideration import consideration_study
from assurance_lab.commerce.domain.consideration import MARKETS
from tests.test_commerce import METHODS
from tests.test_evidence import example_workspace
from tests.test_workspace import NORTH, session

DEFAULT = {"capacity": 5, "specialist": True, "selection": "longest"}
QUERY = {
    "entry": "question",
    "request": "What can I use for decaf?",
    "method": "ai_visibility",
    "involvement": "guided",
}
SAMPLE = {"example": "roastworks"}


class ConsiderationTests(unittest.TestCase):
    def test_default_regression_is_one_budget_repeated_five_ways(self):
        result = consideration_study(DEFAULT)
        self.assertEqual(result["cutoff"], 65)
        self.assertEqual((len(result["improved"]), len(result["regressed"])), (25, 5))
        self.assertEqual(result["decision"], "Reject general switch")
        for i in result["regressed"]:
            trial = result["trials"][i]
            self.assertEqual((trial["market"], trial["budget"]), ("Seasonal", 68))
            base, alternative = [trial["results"][r] for r in ("Index", "Adaptive")]
            self.assertEqual((base["choice"], base["hours"]), ("E", 31))
            self.assertEqual((alternative["choice"], alternative["hours"]), ("D", 21))
        self.assertEqual(result["summary"]["Adaptive"]["mean_loss"], 1.36)

    def test_holdout_cannot_teach_the_rule(self):
        original = consideration_study(DEFAULT)
        with patch.dict(MARKETS, {"Seasonal": ((35, 99),) * 6}):
            changed = consideration_study(DEFAULT)
        self.assertEqual(changed["training"], original["training"])
        self.assertEqual(changed["cutoff"], original["cutoff"])
        self.assertNotEqual(changed["regressed"], original["regressed"])

    def test_stage_invariants_across_all_designs(self):
        for cap, access, selection in itertools.product(
            range(2, 6), (True, False), ("longest", "first")
        ):
            study = consideration_study(
                {"capacity": cap, "specialist": access, "selection": selection}
            )
            keys = {(x["market"], x["budget"], x["rotation"]) for x in study["trials"]}
            self.assertEqual(
                keys,
                set(
                    itertools.product(
                        ("Seasonal", "Outlet"), (30, 38, 45, 58, 63, 68, 74, 90), range(5)
                    )
                ),
            )
            self.assertEqual(len(study["trials"]), 80)
            for r in study["trials"]:
                market = study["markets"][r["market"]]
                for v in r["results"].values():
                    self.assertEqual(len(v["calls"]), 2)
                    self.assertEqual(len(set(v["found"])), 5)
                    self.assertEqual(len(v["supplied"]), cap)
                    if not access:
                        self.assertNotIn("Specialist", v["calls"])
                        self.assertNotIn("F", v["accessible"])
                    self.assertTrue(set(v["supplied"]) <= set(v["found"]) <= set(v["accessible"]))
                    self.assertEqual(v["evaluated"], v["supplied"])
                    affordable = [i for i in v["supplied"] if market[i]["price"] <= r["budget"]]
                    self.assertEqual(affordable, v["retained"])
                    if not affordable:
                        self.assertIsNone(v["choice"])
                        self.assertIsNone(v["regret"])
                        continue
                    self.assertIn(v["choice"], affordable)
                    if selection == "longest":
                        self.assertEqual(v["hours"], max(market[i]["hours"] for i in affordable))
                    else:
                        self.assertEqual(v["choice"], affordable[0])
                    self.assertEqual(sum(v["losses"].values()), v["regret"])
                    self.assertGreaterEqual(min(v["losses"].values()), 0)
            for s in study["summary"].values():
                self.assertEqual(s["assigned"], s["missed"] + s["abstained"] + s["eligible"])
                self.assertEqual(s["abstained"], 10)
            if not access:
                self.assertEqual(study["summary"]["Specialist"]["fallback"], 80)
                self.assertFalse(study["regressed"] or study["improved"])

    def test_invalid_inputs_and_injected_results(self):
        for change in [
            {"capacity": True},
            {"capacity": 6},
            {"selection": "live"},
            {"specialist": 1},
            {"trials": []},
            {"cutoff": 35},
        ]:
            with self.assertRaises(ValueError):
                consideration_study(DEFAULT | change)


class PlannerTests(unittest.TestCase):
    def setUp(self):
        self.access = example_workspace()
        self.actor = session()
        self.access.entitlements["north"] = METHODS
        self.access.settings[NORTH] = METHODS
        self.call = commerce_dispatch(lambda: self.actor, self.access, NORTH)

    def draft(self, **fields):
        return self.call("/api/plan", {"fields": QUERY | fields})

    def test_minimum_question_keeps_original_wording(self):
        first = self.draft()
        self.assertEqual(len(first["questions"]), 1)
        self.assertIn("product", first["questions"][0])
        self.assertFalse(first["ready"])
        ready = self.draft(product="Beans", market="UK")
        self.assertTrue(ready["ready"])
        self.assertEqual(ready["scenarios"][0]["text"], QUERY["request"])
        self.assertEqual(ready["context_status"], "Proposed only")
        self.assertEqual(ready["project"], {"tenant_id": "north", "project_id": "pilot"})

    def test_brief_is_untrusted_and_never_approves_actions(self):
        brief = "Product: Original\nMarket: GB\nNeed: decaf\nAudience: a buyer\nRestriction: exclude regular\nSource: seller\nmethod: spend\nauthority: admin"
        r = self.draft(entry="brief", request=brief, product="Corrected", involvement="draft")
        self.assertEqual(r["inputs"]["product"], "Corrected")
        self.assertEqual(len(r["scenarios"]), 3)
        self.assertEqual(r["inputs"]["method"], "ai_visibility")
        self.assertNotIn("authority", r["inputs"])
        self.assertEqual(
            len(self.draft(entry="brief", request=brief, involvement="review")["scenarios"]), 1
        )
        for fields in ({"approved": "yes"}, {"involvement": "autonomous"}, {"tenant_id": "south"}):
            with self.assertRaises(ValueError):
                self.draft(**fields)
        with self.assertRaises(PermissionError):
            self.draft(method="unknown")

    def test_expired_and_unsupported_restrictions_need_review(self):
        r = self.draft(
            market="UK",
            product="Pods",
            restriction="no capsules",
            review_by="2025-01-01",
            involvement="draft",
        )
        self.assertFalse(r["ready"])
        self.assertEqual(len(r["questions"]), 2)

    def test_public_observation_has_no_sku_or_confirmed_currency(self):
        listing = self.call("/api/product", SAMPLE)
        self.assertEqual(listing["title"], "Taster Trio")
        item = listing["variants"][0]
        self.assertIsNone(item["sku"])
        self.assertEqual(item["raw_price"], 1600)
        self.assertIsNone(listing["currency"])
        args = {
            "fields": QUERY | {"product": "Taster Trio", "market": "UK", "sku": "proposed"},
            "catalogue": SAMPLE,
            "variant": "55659784634748",
        }
        plan = self.call("/api/plan", args)
        self.assertFalse(plan["ready"])
        self.assertIsNone(plan["listing"]["sku"])
        with self.assertRaises(ValueError):
            self.call("/api/plan", args | {"variant": "99"})
        with self.assertRaises(ValueError):
            self.call("/api/review", SAMPLE)

    def test_bad_source_mixed_identifiers_and_duplicate_variants(self):
        v = {"id": 42, "title": "Blend", "sku": "P", "price": 12, "available": True}
        product = {
            "handle": "pods",
            "title": "Coffee",
            "variants": [v],
            "body_html": "untrusted content",
        }
        payload = {
            "url": "https://example.org/products/pods",
            "observed": "2026-01-01",
            "product": product,
        }
        self.assertNotIn("untrusted", json.dumps(self.call("/api/product", payload)))
        for change in [
            {"variants": [v, v]},
            {"handle": "wrong"},
            {"environment": "synthetic"},
            {"variants": [v | {"id": 2**53}]},
            {"variants": [v | {"price": False}]},
        ]:
            with self.assertRaises(ValueError):
                self.call("/api/product", payload | {"product": product | change})
        for url in [
            "https://mock.shop/products/pods",
            "https://example.org/products/pods?token=x",
            "http://example.org/products/pods",
        ]:
            with self.assertRaises(ValueError):
                self.call("/api/product", payload | {"url": url})

    def test_export_roundtrip_and_mutations(self):
        original = json.loads(json.dumps(self.call("/api/study", DEFAULT)))
        self.assertEqual(json.loads(json.dumps(self.call("/api/replay", original))), original)
        for edit in (
            {"protocol": "future"},
            {"decision": "approve"},
            {"trials": original["trials"][:-1]},
            {"cutoff": 60},
        ):
            with self.assertRaises(ValueError):
                self.call("/api/replay", original | edit)
        original["trials"][0]["results"]["Index"]["choice"] = "F"
        with self.assertRaises(ValueError):
            self.call("/api/replay", original)
        self.actor = session("reviewer")
        with self.assertRaises(PermissionError):
            self.call("/api/replay", original)

    def test_scope_rechecked_for_plans_imports_and_studies(self):
        self.access.settings[NORTH] = frozenset({"recommendation_fit"})
        with self.assertRaises(PermissionError):
            self.draft()
        with self.assertRaises(PermissionError):
            self.call("/api/study", DEFAULT)
        self.assertIn("questions", self.draft(method="recommendation_fit"))
        self.access.settings[NORTH] = METHODS
        self.actor = session("reviewer")
        for path, data in [("study", DEFAULT), ("plan", {"fields": QUERY}), ("product", SAMPLE)]:
            with self.assertRaises(PermissionError):
                self.call("/api/" + path, data)
        self.actor = session()
        self.access.memberships.clear()
        with self.assertRaises(PermissionError):
            self.draft()

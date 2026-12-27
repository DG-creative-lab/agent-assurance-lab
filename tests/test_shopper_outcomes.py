"""Independent checks for the merchant evidence path and the synthetic routing lab."""

import json
import unittest
from unittest.mock import patch

from assurance_lab.bootstrap import commerce_dispatch
from assurance_lab.commerce.adapters import shopify
from assurance_lab.commerce.application import compare_routes
from assurance_lab.commerce.domain import Headphones, routing_trial
from tests.test_commerce import METHODS, manual
from tests.test_evidence import example_workspace
from tests.test_workspace import NORTH, session


def observation():
    record = manual()
    record["capture"]["question"] = "Decaf pods up to £15"
    record["comparison"].update(
        seller="example.myshopify.com", option="Blend", ceiling="15", selected_sku=""
    )
    record["shopify"] = {
        "format": shopify.FORMAT,
        "environment": "merchant",
        "offer": {
            "store": "example.myshopify.com",
            "title": "Example pods",
            "handle": "pods",
            "country": "GB",
            "variant_id": "12",
            "sku": "A",
            "available": True,
            "price": "15.00",
            "currency": "GBP",
            "options": {"Blend": "Decaf"},
            "retrieved": "2026-01-01T18:00:00+00:00",
        },
    }
    return record


class ShopperTests(unittest.TestCase):
    def setUp(self):
        self.access = example_workspace()
        self.access.entitlements["north"] = METHODS
        self.access.settings[NORTH] = METHODS
        self.actor = session()
        self.dispatch = commerce_dispatch(lambda: self.actor, self.access, NORTH)

    def test_same_wording_and_visibility_can_mask_an_unsuitable_product(self):
        for change, expected in [
            ({}, True),
            ({"options": {"Blend": "Regular"}}, False),
            ({"available": False}, False),
            ({"price": "15.01"}, False),
            ({"options": {}}, None),
            ({"retrieved": "2026-01-02T01:00:00Z"}, None),
        ]:
            with self.subTest(change=change):
                record = observation()
                record["shopify"]["offer"].update(change)
                result = self.dispatch("/api/review", record)
                self.assertTrue(result["mention"] and result["fit"])
                self.assertIs(result["offer_check"]["meets"], expected)
                self.assertIsNone(result["handoff"])
                self.assertIsNone(result["purchase"])
                self.assertEqual(result["comparison"]["feedback"], "")
                self.assertEqual(result["comparison"]["landed"], "13")

    def test_feedback_does_not_rewrite_catalogue_checks(self):
        record = observation()
        record["comparison"]["feedback"] = "unsatisfied"
        report = self.dispatch("/api/review", record)
        self.assertTrue(report["offer_check"]["meets"])
        self.assertIn("feedback", report["title"])
        record["comparison"]["feedback"] = "inferred"
        with self.assertRaises(ValueError):
            self.dispatch("/api/review", record)

    def test_wrong_variant_store_market_and_currency_fail_closed(self):
        for change in [
            {"sku": ""},
            {"sku": "Z"},
            {"country": "US"},
            {"currency": "EUR"},
            {"available": 1},
            {"store": "other.myshopify.com"},
            {"retrieved": "2026-01-01"},
            {"price": "Infinity"},
        ]:
            record = observation()
            record["shopify"]["offer"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.dispatch("/api/review", record)
        record = observation()
        record["comparison"]["ceiling"] = "20"
        with self.assertRaises(ValueError):
            self.dispatch("/api/review", record)

    def test_synthetic_files_and_wrong_roles_cannot_enter_client_workflow(self):
        record = observation()
        record["shopify"]["environment"] = "synthetic"
        with self.assertRaises(ValueError):
            self.dispatch("/api/review", record)
        with self.assertRaises(ValueError):
            self.dispatch("/api/review", manual() | {"shopify": compare_routes(80)})
        self.access.settings[NORTH] = frozenset({"ai_visibility"})
        with self.assertRaises(PermissionError):
            self.dispatch("/api/review", observation())
        with self.assertRaises(PermissionError):
            self.dispatch("/api/routes", {"budget": 80})
        self.access.settings[NORTH] = METHODS
        self.actor = session("reviewer")
        with self.assertRaises(PermissionError):
            self.dispatch("/api/routes", {"budget": 80})

    def test_fixed_budget_same_discovery_count_different_quality(self):
        case = self.dispatch("/api/routes", {"budget": 80})
        original, alternative = case["baseline"], case["alternative"]
        for trial in (original, alternative):
            self.assertEqual(len(trial["sources"]), 2)
            self.assertEqual(len(trial["delivered"]), 5)
            self.assertIn(trial["choice"], trial["retained"])
        self.assertEqual((original["lost"], alternative["lost"]), (8, 0))
        self.assertTrue(case["nominated"])
        self.assertFalse(case["adopt"])
        self.assertEqual(case["checks"][0], {"budget": 45, "before": 22, "after": 16})
        self.assertFalse(compare_routes(45)["nominated"])
        for budget in range(35, 101):
            result = compare_routes(budget)
            self.assertNotIn(budget, [case["budget"] for case in result["checks"]])
            for key in ("baseline", "alternative"):
                choice = result[key]["choice"]
                self.assertLessEqual(result["offers"][choice]["price"], budget)
        for invalid in (True, 80.1, 34, 101):
            with self.assertRaises(ValueError):
                compare_routes(invalid)

    def test_no_feasible_offer_has_no_invented_regret(self):
        result = routing_trial({"A": Headphones(100, 24)}, {"shop": ("A",)}, ("shop",), 80)
        self.assertIsNone(result["choice"])
        self.assertIsNone(result["lost"])
        missed = routing_trial(
            {"A": Headphones(100, 24), "B": Headphones(60, 16)}, {"shop": ("A",)}, ("shop",), 80
        )
        self.assertEqual(missed["best"], "B")
        self.assertIsNone(missed["choice"])
        self.assertIsNone(missed["lost"])


class ConnectorTests(unittest.TestCase):
    @patch.object(shopify, "HTTPSConnection")
    def test_fixed_host_market_and_exact_variant_only(self, connection):
        client = connection.return_value
        response = client.getresponse.return_value
        response.status = 200
        variant = {
            "id": "gid://shopify/ProductVariant/12",
            "sku": "A",
            "availableForSale": True,
            "selectedOptions": [{"name": "Blend", "value": "Decaf"}],
            "price": {"amount": "15.0", "currencyCode": "GBP"},
        }
        data = {
            "localization": {"country": {"isoCode": "GB"}},
            "product": {"title": "Pods", "handle": "pods", "variants": {"nodes": [variant]}},
        }
        response.read.return_value = json.dumps({"data": data}).encode()
        host = "example.myshopify.com"
        for bad in ("example.com", "localhost", "bad.myshopify.com/path", "myshopify.com@other"):
            with self.assertRaises(ValueError):
                shopify.fetch(bad, "pods", "12", "GB")
        connection.assert_not_called()
        file = shopify.fetch(host, "pods", "12", "GB")
        self.assertEqual(shopify.read_snapshot(file).sku, "A")
        self.assertEqual(client.request.call_args.args[1], "/api/2026-10/graphql.json")
        self.assertNotIn("mutation", client.request.call_args.kwargs["body"])
        client.close.assert_called_once()
        with self.assertRaises(ValueError):
            shopify.read_snapshot(shopify.fetch("mock.shop", "pods", "12", "GB"))
        for handle, variant_id, country in [
            ("pods", "9", "GB"),
            ("other", "12", "GB"),
            ("pods", "12", "US"),
        ]:
            with self.assertRaises(ValueError):
                shopify.fetch(host, handle, variant_id, country)
        response.read.return_value = json.dumps({"data": data, "errors": [{}]}).encode()
        with self.assertRaises(ValueError):
            shopify.fetch(host, "pods", "12", "GB")

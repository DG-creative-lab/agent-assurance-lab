"""Offline timing of the scoped project action with counterfactual file and scope changes."""

import json
from math import ceil
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter_ns

from assurance_lab.bootstrap import local_dispatch

CLAIM = {"product": "Alder", "market": "UK", "sku": "", "field": "price", "value": "GBP 49"}
PREFIX = "/api/p/Commerce/"


def benchmark(directory, repeats=20):
    app = local_dispatch(directory, demo=True)
    revision = 1
    rows = []
    times = []

    def add(facts):
        nonlocal revision
        source = f"Record: merchant\nProduct: Alder\nMarket: UK\nReview_by: 2099-02-01\nSource: UK terms\n{facts}"
        revision = app(
            PREFIX + "upload",
            {"revision": revision, "text": source, "name": f"terms-{revision}.txt"},
        )["state"]["revision"]

    def probe(condition, expected, **changes):
        payload = {"revision": revision, "claim": {**CLAIM, **changes}}
        for _ in range(repeats):
            start = perf_counter_ns()
            response = app(PREFIX + "validate", payload)
            times.append((perf_counter_ns() - start) / 1_000_000)
            action = response["action"]
            if action == "ask":
                action += "_" + response["missing"]
            if action != expected:
                raise AssertionError(f"{condition} expected {expected}, got {action}")
        rows.append(
            {
                "condition": condition,
                "expected": expected,
                "decision": action,
                "checked": response["checked"],
            }
        )

    probe("Missing scope", "ask_product", product="", market="")
    probe("Missing destination", "ask_market", market="")
    probe("No sources", "hold")
    add("Service_days: 7\nReturn_days: 21\nPrice: GBP 49")
    probe("Exact amount", "supported")
    probe("A different amount", "contradicted", value="GBP 53")
    probe("A different currency", "hold", value="USD 49")
    probe("A different destination", "hold", market="IE")
    probe("Service is known", "found", field="service_days", value="")
    probe("Service does not establish repair", "hold", field="repair_days", value="7")
    probe("Return window does not establish refund time", "hold", field="refund_days", value="21")
    add("SKU: A1\nPrice: GBP 49\nRepair_days: 7")
    probe("Product price and variant agree", "supported")
    probe("Repair only known for one SKU", "ask_sku", field="repair_days", value="7")
    probe("User picks A1", "supported", sku="A1", field="repair_days", value="7")
    add("SKU: A2\nPrice: GBP 53")
    probe("Variant matters", "ask_sku")
    probe("A1 still matches", "supported", sku="A1")
    probe("Product and A2 disagree", "hold", sku="A2")
    return {
        "cases": rows,
        "requests": len(times),
        "p95_ms": round(sorted(times)[ceil(len(times) * 0.95) - 1], 3),
    }


if __name__ == "__main__":
    with TemporaryDirectory() as directory:
        print(json.dumps(benchmark(Path(directory)), indent=2))

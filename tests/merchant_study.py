"""Replay the frozen UK claim sample through the same scoped search as the workspace."""

import json
from datetime import date
from hashlib import sha256
from pathlib import Path

from assurance_lab.commerce.domain.sufficiency import prepare

ROOT = Path(__file__).resolve().parents[1] / "web/src"
DAY = date(2026, 12, 28)
CASES = json.loads((ROOT / "merchant-cases.json").read_text(encoding="utf-8"))


def plan_for(case):
    capture = {
        "answer": case["claim"],
        "citations": [s["source"] for s in case["sources"] if s["cited"]],
        "market": "GB",
        "surface": case["channel"],
    }
    files = [
        {
            "id": s["file"],
            "text": (
                f"Record: web\nSource: {s['source']}\nMarket: GB\nProduct: {case['product']}\n"
                f"Captured: {DAY}\nReview_by: {DAY}\n\n{s['passage']}"
            ),
        }
        for s in case["sources"]
    ]
    return prepare(capture, files, {k: case[k] for k in ("claim", "product")}, DAY)


def coverage():
    import csv

    from tests.shopping_comparison import DOCS, read_study

    series = read_study()
    with (DOCS / "uk-shopping-quality.csv").open() as f:
        eligible = {
            (r["series"], int(r["question_id"]), int(r["repeat"])): int(r["candidate"])
            for r in csv.DictReader(f)
        }
    counts = []
    with (DOCS / "uk-shopping-overlap.csv").open() as f:
        for row in csv.DictReader(f):
            name, q, rep = row["series"], int(row["question_id"]), int(row["repeat"])
            n = int(row["matching_links"])
            if series[name][q, rep]["status"] != "observed" or not 0 <= n <= eligible.pop(
                (name, q, rep)
            ):
                raise ValueError("Invalid overlap")
            counts.append(n)
    if eligible:
        raise ValueError("Missing retained answer")
    return len(counts), sum(bool(x) for x in counts), sum(counts)


def replay():
    from statistics import median

    from assurance_lab.bootstrap import passage_skill
    from assurance_lab.commerce.application.sufficiency import investigate_sources
    from assurance_lab.commerce.application.validator import model_reader
    from assurance_lab.commerce.domain.sufficiency import decide

    skill = passage_skill()

    class Recorded:
        def __init__(self, steps):
            self.steps = iter(steps)

        def complete(self, system, evidence, schema, tokens):
            # Hash of the original instructions before extraction into SKILL.md.
            if (
                sha256(system.encode()).hexdigest()
                != "45b66502c0bbac5012cf124e49e9e25633783ebcd60cfda0470bb0a10dc33c08"
            ):
                raise AssertionError("Recorded responses belong to a different reader procedure.")
            assessment = next(self.steps)["assessment"]
            return {k: assessment[k] for k in ("reason", "quote")}

    rows = json.loads((ROOT / "merchant-run.json").read_text())
    calls = []
    changed = 0
    matched = 0
    for i, (case, row) in enumerate(zip(CASES, rows, strict=True)):
        plan = plan_for(case)
        read = model_reader(Recorded(row["steps"]), skill.instructions)
        result = investigate_sources(plan, read, lambda: None)
        if row["index"] != i or result != {k: row[k] for k in result}:
            raise ValueError("Recorded decision or anchored excerpt changed")
        if len(result["steps"]) != len(row["calls"]):
            raise ValueError("Missing request measurement")
        first = decide({**plan, "sources": plan["sources"][:1]}, result["steps"][:1])
        if first != row["first_pass"]:
            raise ValueError("First pass changed")
        changed += first["action"] != result["decision"]["action"]
        matched += result["decision"]["action"] == case["expected"]
        calls.extend(row["calls"])
    return {
        "cases": len(rows),
        "matches": matched,
        "changed": changed,
        "requests": sum(c["usage"]["requests"] for c in calls),
        "median_ms": median(c["elapsed_ms"] for c in calls),
        "total_ms": sum(c["elapsed_ms"] for c in calls),
        "second_ms": sum(c["elapsed_ms"] for row in rows for c in row["calls"][1:]),
    }


if __name__ == "__main__":
    print("Retained answers, answers with overlap, matching links", coverage())
    print(json.dumps(replay(), indent=2))

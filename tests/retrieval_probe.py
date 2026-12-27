"""Post-hoc 2 × 2 diagnostic. Reuse the original multi-passage observation."""

import argparse
import json

from tests.retrieval_eval import ROOT, decide, readers

PAIRS = (
    ("What is the typical repair turnaround?", "What is the typical tent repair turnaround?"),
    ("What is the shipping fee to Ireland?", "What is the roaster's shipping fee to Ireland?"),
)


def probe(model, original):
    methods = readers()
    if original["model"] != model.name:
        raise ValueError("Use the original model")
    rows = []
    for question, clarified in PAIRS:
        row = next(r for r in original["rows"] if r["question"] == question)
        candidates = row["ranks"]["expanded"]
        expected = row["expected"]
        if expected not in candidates:
            raise ValueError("Missing reference passage")
        results = {}
        for method in ("Expanded + GEPA", "Expanded + manual"):
            cells = {"original": row["decisions"][method]["source"]}
            for label, q, ids in (
                ("reference", question, [expected]),
                ("clarified", clarified, candidates),
                ("both", clarified, [expected]),
            ):
                passages = tuple(original["documents"][row["group"]][i] for i in ids)
                slot = decide(model, methods[method][1], q, passages)
                cells[label] = None if slot is None else ids[slot]
            results[method] = cells
        rows.append(
            {"question": question, "clarified": clarified, "expected": expected, "results": results}
        )
    return {"protocol": "retrieval-scope-probe-v1", "model": model.name, "rows": rows}


if __name__ == "__main__":
    from assurance_lab.harness.adapters.live import LiveModel, development_key

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--openai-organization", required=True, help="12 billable synthetic requests"
    )
    args = parser.parse_args()
    model = LiveModel(
        "openai", development_key(ROOT / ".env.local"), organization=args.openai_organization
    )
    report = probe(model, json.loads((ROOT / "web/src/retrieval-run.json").read_text()))
    report.update(usage=model.usage, served_models=sorted(model.served_models))
    print(json.dumps(report, indent=2))

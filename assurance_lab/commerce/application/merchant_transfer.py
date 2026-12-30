"""One minimal read per note and round, shared by all three shadow routes."""

from datetime import UTC, datetime

from ..domain import claim_change, hybrid_study
from ..domain import merchant_transfer as study
from ..domain.challenges import fingerprint
from ..domain.hybrid import TOOL, priority
from ..ports import StudyReader
from . import hybrid

MODEL = "gpt-6.1-terra"
BINDING = {
    "version": study.VERSION,
    "corpus": study.CORPUS,
    "reviews": study.REVIEWS,
    "model": MODEL,
    "baseline": "claim-change/v1",
    "tool": "compare-claim/v1",
    "minimal": "0f930a7da286d3f8b4e8f832fc40f0f92808db699826ae6aa54eeeec62afb988",
    "schema": "4a63247c97f37117faacff28f4addfa473245acbd5eca8b7990b175b4ee1974c",
    "routes": ["original", "scoped_change", "full"],
}


def verify_routing():
    if (claim_change.VERSION, TOOL) != (BINDING["baseline"], BINDING["tool"]):
        raise ValueError("Different routing protocol")


def run(data, reviews, model: StudyReader, measure, record):
    verify_routing()
    rows = study.freeze(data, reviews)
    if (model.name, fingerprint(hybrid.MINIMAL), fingerprint(hybrid.SCHEMA)) != (
        MODEL,
        BINDING["minimal"],
        BINDING["schema"],
    ):
        raise ValueError("Unexpected merchant study model or prompt")
    start = {"binding": BINDING, "started": datetime.now(UTC).isoformat()}
    return hybrid.record_reads(study.schedule(rows), start, model, measure, record)


def replay(data, reviews, report):
    """Keep the complete case denominator. Score each repetition separately."""
    verify_routing()
    rows = study.freeze(data, reviews)
    if fingerprint(report) != study.RECORDING or report["binding"] != BINDING:
        raise ValueError("Different merchant comparison protocol or recording")
    calls = {
        (c["id"], c["round"]): c for c in hybrid.check_reads(study.schedule(rows), report["calls"])
    }
    # Keep the post-hoc removal check separate from the three prespecified arms.
    routes = [*BINDING["routes"], "delegate_changes"]
    for row in rows:
        evidence = row["input"]
        impact = hybrid_study.baseline(evidence)
        row["rule"] = impact["claims"][0]["reason"]
        row["reads"] = []
        for repeat in (1, 2):
            result = calls[row["id"], repeat]["result"]
            decisions = {}
            for route in routes:
                if route == "full":
                    decisions[route] = {"priority": priority(result), "used_model": True}
                else:
                    decision = hybrid.triage(impact, evidence, lambda _, r=result: r, route=route)
                    decisions[route] = {k: decision[k] for k in ("priority", "used_model")}
            row["reads"].append({"result": result, "decisions": decisions})
    profiles = [{route: _profile(rows, route, calls, i) for route in routes} for i in (1, 2)]
    return {
        "binding": report["binding"],
        "recording": study.RECORDING,
        "started": report["started"],
        "cases": rows,
        "disputed": [c["id"] for c in rows if not c["agreed"]],
        "flips": {
            key: [
                c["id"]
                for c in rows
                if len({r["decisions"][key]["priority"] for r in c["reads"]}) > 1
            ]
            for key in routes
        },
        "verdict_flips": [
            c["id"] for c in rows if len({r["result"]["verdict"] for r in c["reads"]}) > 1
        ],
    }, profiles


def _profile(cases, route, calls, repeat):
    rows = []
    used = []
    for c in cases:
        decision = c["reads"][repeat - 1]["decisions"][route]
        if decision["used_model"]:
            used.append(calls[c["id"], repeat])
        rows.append(
            {
                "id": c["id"],
                "product": c["input"]["product"],
                "rule": c["rule"],
                "kind": c["kind"],
                "expected": c["expected"],
                "prediction": decision["priority"],
                "read": decision["used_model"],
            }
        )
    pairs = [(r["expected"], r["prediction"]) for r in rows]
    return {"cases": rows, "score": hybrid_study.outcomes(pairs, used)}

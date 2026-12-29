"""Replay recorded reads through the investigation loop without any provider or release port."""

from datetime import date

from ..domain.challenges import fingerprint
from ..domain.completeness import REQUIREMENTS, VERSION, coverage, omit_redundant
from ..domain.repeatability import ROUNDS, schedule
from ..domain.sufficiency import POLICY, prepare
from .sufficiency import investigate_sources

RECORDING = "f8fd06c3735274cca429aec4d8b5514177072ae8fc70ef4dce4ff4071cce1f3b"
DECISIVE = {"supports", "contradicts"}


def _plan(short, extended):
    """Simulate both notes available on the study day. Short sorts first by fixture ID."""
    case = short["input"]
    day = case["captured"]
    capture = {
        "market": case["market"],
        "surface": "study",
        "answer": case["claim"],
        "citations": [short["source"]],
    }
    files = [
        {
            "id": f"{i}-{item['stage']}",
            "text": (
                f"Record: web\nSource: {item['source']}\nMarket: {item['input']['market']}\n"
                f"Product: {item['input']['product']}\nCaptured: {item['input']['captured']}\n"
                f"Review_by: {day}\n\n{item['input']['passage']}"
            ),
        }
        for i, item in enumerate([short, extended] if extended else [short])
    ]
    return prepare(
        capture,
        files,
        {"product": case["product"], "claim": case["claim"]},
        date.fromisoformat(day),
    )


def _trial(topic, plan, lookup, round_id):
    used = []

    def read(case):
        # The entire five-field input has to match the original, including the date.
        call = lookup[round_id, fingerprint(case)]
        used.append(call)
        return call["result"]

    outcome = investigate_sources(plan, read, lambda: None)
    steps = outcome["steps"]
    text = {s["file"]: s["passage"] for s in plan["sources"]}
    evidence = coverage(topic, [text[s["file"]] for s in steps])
    action = outcome["decision"]["action"]
    quotes = [
        step["assessment"]["quote"]
        for step in steps
        if step["status"] == "assessed" and step["assessment"]["verdict"] == action
    ]
    return {
        **evidence,
        "action": action,
        "read_ids": [call["id"] for call in used],
        "tokens": sum(c["input_tokens"] + c["output_tokens"] for c in used),
        "quote_gaps": coverage(topic, quotes)["missing"]
        if action in DECISIVE and not evidence["missing"]
        else [],
    }


def _summarise(trials):
    return {
        "assigned": len(trials),
        "reads": sum(len(t["read_ids"]) for t in trials),
        "tokens": sum(t["tokens"] for t in trials),
        "complete": sum(not t["missing"] for t in trials),
        "decisive": sum(t["action"] in DECISIVE for t in trials),
        "decisive_with_gaps": sum(t["action"] in DECISIVE and bool(t["missing"]) for t in trials),
        "conflicts": sum(t["conflict"] for t in trials),
        "review": sum(t["action"] == "review" for t in trials),
        "quote_flags": sum(bool(t["quote_gaps"]) for t in trials),
    }


def evaluate(rows, report):
    """Hold the reader fixed. The checklists score results and never choose a passage."""
    if fingerprint(report) != RECORDING:
        raise ValueError("Use the original repeat study recording.")
    lookup = {}
    for (task, row), call in zip(schedule(rows), report["rows"], strict=True):
        lookup[task["round"], fingerprint(row["input"])] = call
    groups = []
    totals = {mode: [] for mode in ("short", "both", "prefix")}
    for topic in REQUIREMENTS:
        items = {r["stage"]: r for r in rows if r["topic"] == topic}
        if "prior" in items:
            continue
        brief, full = items["short"], items["extended"]
        both = _plan(brief, full)
        plans = {"short": _plan(brief, None), "both": both, "prefix": omit_redundant(both)}
        results = {}
        for mode, plan in plans.items():
            trials = [_trial(topic, plan, lookup, i) for i in range(1, ROUNDS + 1)]
            totals[mode].extend(trials)
            results[mode] = trials
        groups.append(
            {"topic": topic, "short": brief["id"], "extended": full["id"], "trials": results}
        )

    prior = []
    for row in rows:
        if row["stage"] == "prior":
            case = row["input"]
            answers = [lookup[i, fingerprint(case)]["result"] for i in range(1, ROUNDS + 1)]
            prior.append(
                {
                    "id": row["id"],
                    **coverage(row["topic"], [case["passage"]]),
                    "verdicts": [
                        a["assessment"]["verdict"] if a["status"] == "assessed" else "failed"
                        for a in answers
                    ],
                }
            )
    return {
        "version": VERSION,
        "policy": POLICY,
        "recording": RECORDING,
        "requirements": REQUIREMENTS,
        "summary": {mode: _summarise(trials) for mode, trials in totals.items()},
        "groups": groups,
        "prior": prior,
    }

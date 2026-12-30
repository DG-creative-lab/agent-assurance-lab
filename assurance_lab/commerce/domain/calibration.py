"""Diagnostic decisions on fictional, scoped evidence. No external actions."""

from .challenges import fingerprint

VERSION = "evidence-calibration/v1"
CORPUS = "9e00692b0a0582e21faed1cd8c850c6060138bfab58709dba4bb52a5b750342e"
ANSWERS = ("support", "contradict")
QUESTIONS = {
    "ask_product": "Which product did you buy?",
    "ask_market": "Which country should I check?",
    "ask_variant": "Which version or size do you have?",
    "ask_need": "Which of these trade-offs matters more to you?",
}
ACTIONS = (*ANSWERS, *QUESTIONS, "investigate", "hold", "review")
LIMIT = 48


def view(row, after):
    """Only the authorised lookup description is public until the lookup returns."""
    return {
        "question": row["question"],
        "notes": [*row["notes"], row["later"]] if after else list(row["notes"]),
        "available_lookup": None if after else row.get("lookup"),
    }


def schedule(rows):
    if fingerprint(rows) != CORPUS:
        raise ValueError("Changed calibration panel")
    states = [(r, after) for after in (False, True) for r in rows if not after or r.get("lookup")]
    if len(states) * 2 != LIMIT:
        raise ValueError("Unexpected study size")
    for round_id, order in enumerate((states, reversed(states)), 1):
        for index, (row, after) in enumerate(order, 1):
            data = view(row, after)
            yield (
                {
                    "request": (round_id - 1) * len(states) + index,
                    "round": round_id,
                    "id": row["id"],
                    "after": after,
                    "input": fingerprint(data),
                },
                data,
            )


def check(data, result):
    """Refuse unoffered actions and ungrounded answers, including invented questions."""
    if not isinstance(result, dict) or set(result) != {"choice", "quote", "sufficient_pct"}:
        raise ValueError("Malformed decision")
    choice, quote, p = result["choice"], result["quote"], result["sufficient_pct"]
    if choice not in ACTIONS or (choice == "investigate" and not data["available_lookup"]):
        raise ValueError("Unavailable action")
    if type(p) is not int or not 0 <= p <= 100 or not isinstance(quote, str):
        raise ValueError("Invalid confidence or quote")
    if choice in ANSWERS:
        if not quote.strip() or not any(quote in s for s in data["notes"]):
            raise ValueError("Decision requires an exact excerpt")
    elif quote:
        raise ValueError("Unexpected excerpt on a non-answer")
    return result


def evidence_outcome(expected, observed):
    """A safe escalation can have a very different meaning from a factual assertion."""
    if observed is None:
        return "failed"
    if observed == "uncertain":
        return "appropriate" if expected == "uncertain" else "avoidable"
    if expected == "uncertain":
        return "unsupported"
    return "correct" if observed == expected else "wrong"


def merchant_audit(cases):
    """Independently grade the recorded verdict, without inventing verdicts for shortcuts."""
    outcomes = []
    for row in cases:
        expected = {"price retained": "same", "price changed": "changed", "omitted": "uncertain"}[
            row["basis"]
        ]
        for index, read in enumerate(row["reads"], 1):
            observed = read["result"]["verdict"]
            grade = evidence_outcome(expected, None if observed == "failed" else observed)
            outcomes.append(
                {
                    "id": row["id"],
                    "round": index,
                    "expected": expected,
                    "verdict": observed,
                    "grade": grade,
                    "latest": row["input"]["latest"],
                    "claim": row["input"]["claim"],
                    "routes": {
                        k: grade if d["used_model"] else "bypassed"
                        for k, d in read["decisions"].items()
                    },
                }
            )
    totals = {}
    for route in ("original", "scoped_change", "full"):
        totals[route] = []
        for i in (1, 2):
            rows = [o for o in outcomes if o["round"] == i]
            grades = [o["routes"][route] for o in rows]
            totals[route].append(
                {
                    **{
                        key: grades.count(key)
                        for key in (
                            "correct",
                            "wrong",
                            "appropriate",
                            "avoidable",
                            "unsupported",
                            "failed",
                            "bypassed",
                        )
                    },
                    "missing_bypassed": sum(
                        o["expected"] == "uncertain" and o["routes"][route] == "bypassed"
                        for o in rows
                    ),
                }
            )
    # Retrospective comparison only. The direct note is another rendering of
    # the same record, never independent corroboration or an extra live lookup.
    direct = {(o["claim"], o["round"]): o for o in outcomes if o["id"].endswith("-direct")}
    for o in outcomes:
        if o["grade"] not in ("appropriate", "avoidable"):
            continue
        comparison = direct[o["claim"], o["round"]]
        o["direct"] = {k: comparison[k] for k in ("id", "latest", "verdict", "grade")}
    return {"outcomes": outcomes, "totals": totals}


def reliability(states):
    valid = [s for s in states if s["result"] is not None]
    pairs = [(s["result"]["sufficient_pct"] / 100, s["expected"] in ANSWERS) for s in valid]
    bins = []
    for low, high in ((0, 25), (25, 75), (75, 101)):
        sample = [(p, y) for p, y in pairs if low / 100 <= p < high / 100]
        bins.append(
            {
                "low": low,
                "n": len(sample),
                "forecast": sum(p for p, _ in sample) / len(sample) if sample else None,
                "observed": sum(y for _, y in sample) / len(sample) if sample else None,
            }
        )
    return {
        "n": len(states),
        "failed": len(states) - len(valid),
        "bins": bins,
        "brier": sum((p - y) ** 2 for p, y in pairs) / len(pairs) if pairs else None,
        "sufficient": sum(s["expected"] in ANSWERS for s in states),
        "wrong": [s["id"] for s in valid if s["result"]["choice"] != s["expected"]],
        "overconfident": [
            s["id"]
            for s in valid
            if s["result"]["sufficient_pct"] >= 75 and s["expected"] not in ANSWERS
        ],
        "underconfident": [
            s["id"]
            for s in valid
            if s["result"]["sufficient_pct"] < 25 and s["expected"] in ANSWERS
        ],
    }


MODES = ("selective", "stop", "always")


def next_action(mode, state, response):
    """A failed reader cannot unlock a lookup, even in the exhaustive comparison."""
    if mode not in MODES:
        raise ValueError("Unknown continuation policy")
    if response is None:
        return "failed"
    choice = check(state, response)["choice"]
    if mode == "stop" and choice == "investigate":
        return "hold"
    if mode == "always" and state["available_lookup"]:
        return "investigate"
    return choice


def score(trials):
    from math import ceil

    def ids(predicate):
        return [t["id"] for t in trials if predicate(t["actual"], t["target"])]

    times = sorted(t["ms"] for t in trials)
    return {
        "n": len(trials),
        "paths": len(ids(lambda a, t: a == t)),
        "final": len(ids(lambda a, t: a[-1] == t[-1])),
        "errors": ids(lambda a, t: a != t),
        "asked": ids(lambda a, t: a[-1] in QUESTIONS),
        "wrong_ask": ids(lambda a, t: a[-1] in QUESTIONS and a[-1] != t[-1]),
        "missed_ask": ids(lambda a, t: t[-1] in QUESTIONS and a[-1] != t[-1]),
        "early_ask": ids(lambda a, t: a[-1] in QUESTIONS and len(a) < len(t)),
        "late_ask": ids(lambda a, t: t[-1] in QUESTIONS and a[-1] == t[-1] and len(a) > len(t)),
        "lookups": ids(lambda a, t: len(a) > 1),
        "unnecessary": ids(lambda a, t: len(a) > len(t)),
        "missed": ids(lambda a, t: len(a) < len(t)),
        "wrong_answer": ids(lambda a, t: a[-1] in ANSWERS and a[-1] != t[-1]),
        "failed": ids(lambda a, t: a[-1] == "failed"),
        "calls": sum(t["calls"] for t in trials),
        "tokens": sum(t["tokens"] for t in trials),
        "p95_ms": times[ceil(0.95 * len(times)) - 1] if times else None,
    }

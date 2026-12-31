"""Cost and evidence boundaries for the optional second note in a public study."""

from . import adaptive

# Integer millionths of a US dollar, standard uncached short-context list prices.
RATES = {"input": 1, "output": 5, "search": 10000}
LOCAL = {"micro_usd": 0, "ms": 0}


def model_price(call):
    return call["input_tokens"] * RATES["input"] + call["output_tokens"] * RATES["output"]


def web_quote(calls):
    from statistics import median

    readings = [c for c in calls if c["kind"] == "web"]
    return {
        "micro_usd": median(model_price(c) + RATES["search"] for c in readings),
        "ms": median(c["ms"] for c in readings),
    }


def valid_assessment(state, result):
    if not isinstance(result, dict) or set(result) != {"answer", "choice"}:
        return False
    return adaptive.valid_answer(state, result["answer"]) and adaptive.valid_choice(
        state, result["choice"]
    )


METHODS = ("stop", "always", "uncertain", "separate", "combined", "priced")
SCENARIOS = ("saved", "web", "missing", "budget", "timeout")
TIMEOUT_MS = 6000


def scenario(name, price):
    if name not in SCENARIOS:
        raise ValueError("Unknown lookup condition.")
    quote = LOCAL if name == "saved" else price
    return {
        **quote,
        "available": name != "missing",
        "budget": 0 if name == "budget" else quote["micro_usd"],
    }


def blocked(offer):
    if type(offer["available"]) is not bool or any(
        type(offer[k]) is not int or offer[k] < 0 for k in ("micro_usd", "ms", "budget")
    ):
        raise ValueError("Invalid lookup terms.")
    if not offer["available"]:
        return "missing"
    if offer["micro_usd"] > offer["budget"]:
        return "budget"
    return None


def fallback(answer):
    # An unresolved lookup must never turn a tentative firm answer into a finding.
    if not answer:
        return None
    if answer["finding"] in ("insufficient", "ask"):
        return answer
    return {"finding": "insufficient", "reason": "The requested evidence was unavailable."}


def evaluate(trace, target):
    action = trace["action"]
    stage = "after" if trace["status"] == "opened" else "before"
    finding = trace["answer"]["finding"] if trace["answer"] else "failed"
    precluded = trace["status"] in ("missing", "budget")
    wanted = "stop" if precluded else target["action"]
    expected = target["before"] if precluded or trace["status"] == "timeout" else target["after"]
    route = action == wanted if wanted else None
    correct = finding == expected if expected else None
    visible = target[stage]
    return {
        **trace,
        "finding": finding,
        "route": route,
        "expected": expected,
        "wanted": wanted,
        "correct": correct,
        "passed": route and correct if None not in (route, correct) else None,
        "visible_match": finding == visible if visible else None,
        "unsupported": finding in ("supports", "contradicts")
        and visible is not None
        and finding != visible,
        "missed_question": expected == "ask" and finding != "ask",
        "extra_question": finding == "ask" and expected not in (None, "ask"),
        "delayed_question": finding == "ask" and target["before"] == "ask" and action == "open",
        "full_match": finding == target["after"] if target["after"] else None,
    }


def summarize(rows):
    from math import ceil

    judged = [r for r in rows if r["route"] is not None]
    opens = sum(r["action"] == "open" for r in judged)
    hits = sum(r["action"] == "open" and r["route"] for r in judged)
    needed = sum(r["wanted"] == "open" for r in judged)
    paths = {}
    for r in rows:
        paths.setdefault(r["id"], set()).add((r["action"], r["finding"]))
    result = {
        "trials": len(rows),
        "matched": sum(r["passed"] is True for r in rows),
        "eligible": sum(r["passed"] is not None for r in rows),
        "answers": sum(r["correct"] is True for r in rows),
        "visible_answers": sum(r["visible_match"] is True for r in rows),
        "full_answers": sum(r["full_match"] is True for r in rows),
        "hits": hits,
        "opened": opens,
        "needed": needed,
        "precision": hits / opens if opens else None,
        "recall": hits / needed if needed else None,
        "extra": opens - hits,
        "missed": needed - hits,
        "failures": sum(r["finding"] == "failed" for r in rows),
        "timeouts": sum(r["status"] == "timeout" for r in rows),
        "questions": sum(r["finding"] == "ask" for r in rows),
        "avoidable": sum(
            r["finding"] == "insufficient" and r["expected"] not in ("insufficient", None)
            for r in rows
        ),
        "uncertain": sum(r["finding"] == "insufficient" for r in rows),
        "flips": sorted(k for k, p in paths.items() if len(p) > 1),
        "p95_ms": sorted(r["ms"] for r in rows)[ceil(0.95 * len(rows)) - 1],
    }
    for key in (
        "requests",
        "tokens",
        "model_cost",
        "lookup_cost",
        "unsupported",
        "extra_question",
        "missed_question",
        "delayed_question",
    ):
        result[key] = sum(r[key] for r in rows)
    result["total_cost"] = result["model_cost"] + result["lookup_cost"]
    return result

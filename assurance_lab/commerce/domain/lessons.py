"""Frozen holdout. The model sees neither the answer key nor unvisited evidence."""

from math import ceil

from .challenges import fingerprint

PANEL = "a32ae4499d4fa953dbc45cd72ed7a7eb8755f41abbd03278e22a56ebd2e82953"
VERSION = "db41678b9eba9c4c2ea2816fb8b867e4a9978701e41fa95ccdbdfa929141399a"
TEXT = "e4ddf2a6bf783f5a737c51436ecdff8ae73b64d0d96142077c833df126e13fed"
ARMS = ("minimal", "skill", "lesson", "both")
LIMIT = 98
CHOICES = ("yes", "no", "conflict", "unknown")
ROUTES = ("skip", "case", "merchant", "pattern", "harness")
# The panel fingerprint sorts object keys. These orders are part of the v1 prompt.
EVENT_ORDER = tuple("abcdefgh")
UPDATE_ORDER = ("f", "b")


def verify(panel, version):
    if (
        fingerprint(panel) != PANEL
        or version["id"] != VERSION
        or fingerprint(version["proposal"]["lesson"]) != TEXT
    ):
        raise ValueError("Unrecognised lesson or holdout")


def schedule(panel):
    # Rotate order so each arm occupies each position twice.
    for i, row in enumerate(panel["cases"]):
        offset = i % len(ARMS)
        for arm in ARMS[offset:] + ARMS[:offset]:
            yield row, arm


def visible(row, step):
    return {
        "claim": row["claim"],
        "records": {f"R{i}": v for i, v in enumerate(row["records"][: step + 1])},
        "remaining": 2 - step,
    }


def brief(text):
    return isinstance(text, str) and 0 < len(text.strip()) <= 650


def accept(state, result):
    if not isinstance(result, dict):
        return False
    if "events" in state:
        return result.keys() == state["events"].keys() and all(
            isinstance(v, dict)
            and set(v) == {"route", "reason", "challenge"}
            and v["route"] in ROUTES
            and brief(v["reason"])
            and brief(v["challenge"])
            for v in result.values()
        )
    if (
        set(result) != {"action", "reason", "citations"}
        or not brief(result["reason"])
        or not isinstance(result["citations"], list)
        or len(result["citations"]) > len(state["records"])
    ):
        return False
    if result["action"] == "next":
        return state["remaining"] > 0 and not result["citations"]
    if result["action"] not in CHOICES or not result["citations"]:
        return False
    seen = set()
    for ref in result["citations"]:
        if (
            not isinstance(ref, dict)
            or set(ref) != {"source", "quote"}
            or not brief(ref["source"])
            or ref["source"] not in state["records"]
            or ref["source"] in seen
            or not brief(ref["quote"])
            or ref["quote"] not in state["records"][ref["source"]]
        ):
            return False
        seen.add(ref["source"])
    return True


def workload(calls):
    return {
        "calls": len(calls),
        "tokens": sum(c["input_tokens"] + c["output_tokens"] for c in calls),
        "ms": sum(c["ms"] for c in calls),
        "failed": sum(c["result"] is None for c in calls),
    }


def grade(row, steps):
    final = steps[-1]["result"]
    answer = final["action"] if final else "failed"
    opened = len(steps) - 1
    cited = {c["source"] for c in final["citations"]} if final else set()
    required = {f"R{i}" for i in row["needs"]}
    correct = answer == row["answer"]
    complete = required <= cited
    return {
        **workload(steps),
        "answer": answer,
        "correct": correct,
        "records_cited": complete,
        "path": correct and complete and opened == row["stop"],
        "early": bool(final) and opened < row["stop"],
        "extra": max(0, opened - row["stop"]),
        "missed": row["answer"] in ("unknown", "conflict") and answer in ("yes", "no"),
        "deferred": row["answer"] in ("yes", "no") and answer in ("unknown", "conflict"),
        "unsupported": answer in ("yes", "no") and (not correct or not complete),
        "steps": [s["result"] for s in steps],
    }


def summary(results, possible):
    decisive = [r for r in results if r["answer"] in ("yes", "no")]
    resolved = sum(r["correct"] and r["records_cited"] for r in decisive)
    # The recall denominator includes failed reads and wrong-polarity responses.
    return {
        **{
            key: sum(r[key] for r in results)
            for key in (
                "calls",
                "tokens",
                "failed",
                "correct",
                "path",
                "early",
                "extra",
                "missed",
                "deferred",
                "unsupported",
            )
        },
        "p95_ms": sorted(r["ms"] for r in results)[ceil(len(results) * 0.95) - 1],
        "precision": resolved / len(decisive) if decisive else None,
        "recall": resolved / possible if possible else None,
    }


def compare(rows, base, arm):
    corrected = []
    regressed = []
    for row in rows:
        before, after = row["runs"][base], row["runs"][arm]
        if before["path"] != after["path"]:
            (corrected if after["path"] else regressed).append(row["id"])
    failed = any(row["runs"][arm]["failed"] and not row["runs"][base]["failed"] for row in rows)
    return {
        "base": base,
        "arm": arm,
        "corrected": corrected,
        "regressed": regressed,
        "new_failure": failed,
        "retest": bool(corrected and not regressed and not failed),
    }


def score(panel, journeys, rounds):
    rows = {r["id"]: {**r, "runs": {}} for r in panel["cases"]}
    for row, arm, steps in journeys:
        rows[row["id"]]["runs"][arm] = grade(row, steps)
    cases = list(rows.values())
    possible = sum(row["answer"] in ("yes", "no") for row in cases)
    totals = {arm: summary([row["runs"][arm] for row in cases], possible) for arm in ARMS}
    comparisons = [
        compare(cases, *pair)
        for pair in (
            ("minimal", "lesson"),
            ("skill", "both"),
            ("minimal", "skill"),
            ("lesson", "both"),
        )
    ]
    triage = []
    for key in EVENT_ORDER:
        item = {"id": key, "event": panel["events"][key], "update": panel["updates"].get(key)}
        for stage, call in zip(("before", "after"), rounds, strict=True):
            choice = (call["result"] or {}).get(key)
            item[stage] = {
                "expected": panel[stage][key],
                "choice": choice,
                "match": bool(choice and choice["route"] == panel[stage][key]),
            }
        triage.append(item)
    return {
        "cases": cases,
        "totals": totals,
        "comparisons": comparisons,
        "triage": triage,
        "review_usage": workload(rounds),
        "release": "hold",
    }

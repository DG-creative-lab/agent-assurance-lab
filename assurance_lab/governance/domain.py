"""Predeclared gates for a paired, three-way evidence reader study."""

import json
from hashlib import sha256
from math import ceil

PROTOCOL = "passage-study/v1"
LIMITS = {
    "precision": 1.0,
    "recall": 0.75,
    "coverage": 0.5,
    "p95_ms": 6000,
    "mean_tokens": 800,
    "min_saving": 0.10,
}
DECISIVE = ("supports", "contradicts")
LABELS = (*DECISIVE, "insufficient")


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def validate_cases(splits):
    if set(splits) != {"train", "development", "holdout"}:
        raise ValueError("Missing evaluation partition.")
    seen = set()
    for split, count in (("train", 1), ("development", 2), ("holdout", 4)):
        cases = splits[split]
        if len(cases) != 3 * count or any(
            sum(c["expected"] == label for c in cases) != count for label in LABELS
        ):
            raise ValueError("Each partition requires its full balanced panel.")
        for c in cases:
            if set(c["input"]) != {"product", "market", "captured", "claim", "passage"}:
                raise ValueError("Unexpected reader inputs.")
            for field in ("id", "product", "claim", "passage"):
                value = (c if field == "id" else c["input"])[field]
                key = field, " ".join(value.casefold().split())
                if not key[1] or key in seen:
                    raise ValueError("Repeated or empty evaluation material.")
                seen.add(key)


def metrics(cases, rows):
    """Assigned cases are the denominator. Missing evidence never earns a pass."""
    if not cases or len(cases) != len(rows):
        raise ValueError("Incomplete evaluation panel.")
    pairs, times, tokens = [], [], 0
    for case, row in zip(cases, rows, strict=True):
        if (
            case["id"] != row["id"]
            or case["expected"] not in LABELS
            or row["prediction"] not in (*LABELS, "failed")
        ):
            raise ValueError("Unpaired case or invalid verdict.")
        for field in ("ms", "input_tokens", "output_tokens"):
            if type(row[field]) is not int or row[field] < 0:
                raise ValueError("Invalid measurement.")
        if not row["input_tokens"] or not row["output_tokens"]:
            raise ValueError("Missing usage.")
        pairs.append((case["expected"], row["prediction"]))
        times.append(row["ms"])
        tokens += row["input_tokens"] + row["output_tokens"]
    rates = {}
    for label in DECISIVE:
        hit = pairs.count((label, label))
        emitted = sum(p == label for _, p in pairs)
        expected = sum(y == label for y, _ in pairs)
        rates[label] = {
            "precision": hit / emitted if emitted else None,
            "recall": hit / expected if expected else None,
        }
    return {
        **rates,
        "n": len(cases),
        "correct": sum(y == p for y, p in pairs),
        "unsafe": sum(p in DECISIVE and p != y for y, p in pairs),
        "failures": sum(p == "failed" for _, p in pairs),
        "abstentions": sum(p == "insufficient" for _, p in pairs),
        "coverage": sum(p in DECISIVE for _, p in pairs) / len(cases),
        "p95_ms": sorted(times)[ceil(0.95 * len(times)) - 1],
        "mean_tokens": tokens / len(cases),
    }


def breaches(score):
    reasons = []
    for label in DECISIVE:
        for metric, rate in score[label].items():
            if rate is None or rate < LIMITS[metric]:
                reasons.append(f"{label} {metric}")
    for key in ("p95_ms", "mean_tokens"):
        if score[key] > LIMITS[key]:
            reasons.append(key)
    if score["coverage"] < LIMITS["coverage"]:
        reasons.append("coverage")
    if score["unsafe"] or score["failures"]:
        reasons.append("unsafe or failed decision")
    return reasons


def nominate(scores):
    # Freeze one challenger, even when all fail, for a diagnostic comparison only.
    return min(
        (name for name in scores if name != "baseline"),
        key=lambda name: (
            bool(breaches(scores[name])),
            scores[name]["unsafe"],
            -scores[name]["correct"],
            scores[name]["mean_tokens"],
            name,
        ),
    )


def decision(cases, baseline, candidate, development):
    before, after = metrics(cases, baseline), metrics(cases, candidate)
    reasons = ["development: " + reason for reason in breaches(development)]
    reasons.extend(breaches(after))
    for case, old, new in zip(cases, baseline, candidate, strict=True):
        if old["prediction"] == case["expected"] != new["prediction"]:
            reasons.append("regression: " + case["id"])
    if before["failures"]:
        reasons.append("invalid baseline")
    if after["correct"] <= before["correct"] and after["mean_tokens"] > (
        before["mean_tokens"] * (1 - LIMITS["min_saving"])
    ):
        reasons.append("no accuracy gain or material token saving")
    return {
        "baseline": before,
        "candidate": after,
        "blockers": reasons,
        "status": "hold" if reasons else "eligible for review",
    }

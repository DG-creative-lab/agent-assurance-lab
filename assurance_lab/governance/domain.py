"""Predeclared gates for a paired, three-way evidence reader study."""

import json
import re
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


SUBSTITUTION = "claim-substitution/v1"


def substitution_axis(reference, candidate):
    """Accept a new model OR a versioned replacement for the same skill."""
    if set(reference) != set(candidate) or not all(isinstance(v, str) for v in candidate.values()):
        raise ValueError("Different binding fields.")
    changed = {key for key in reference if reference[key] != candidate[key]}
    if changed == {"model"} and re.fullmatch(
        r"[a-zA-Z0-9][a-zA-Z0-9._:-]{0,127}", candidate["model"]
    ):
        return "model"
    if (
        changed == {"version", "skill_sha256"}
        and re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", candidate["version"])
        and re.fullmatch(r"[0-9a-f]{64}", candidate["skill_sha256"])
    ):
        return "skill"
    raise ValueError("Change only the model or both the skill version and its digest.")


def substitution_decision(before, after):
    """Diagnostic triage only. Exposed cases can never qualify a production change."""
    improvements, regressions, delegated, saved = [], [], [], []
    for a, b in zip(before["cases"], after["cases"], strict=True):
        if any(a[k] != b[k] for k in ("id", "expected", "rule", "kind", "product")):
            raise ValueError("Unpaired substitution case.")
        if a["read"] != b["read"]:
            (delegated if b["read"] else saved).append(a["id"])
        if a["prediction"] != b["prediction"]:
            (improvements if b["prediction"] == b["expected"] else regressions).append(
                {k: a[k] for k in ("id", "product", "kind", "rule", "expected")}
            )

    old, new = before["score"], after["score"]
    extra_tokens = (
        new["input_tokens"] + new["output_tokens"] - old["input_tokens"] - old["output_tokens"]
    )
    blockers = []
    if new["missed"]:
        blockers.append("A required review moved to Watch.")
    if regressions:
        blockers.append("A previously correct decision regressed.")
    if new["failed"] or old["failed"]:
        blockers.append("A required model read failed.")
    if new["uncertain"] > old["uncertain"]:
        blockers.append("More decisions relied on uncertainty.")
    if new["p95_ms"] is not None and new["p95_ms"] > LIMITS["p95_ms"]:
        blockers.append("Call latency exceeded the pilot limit.")
    saving = -extra_tokens / (old["input_tokens"] + old["output_tokens"]) if old["requests"] else 0
    if not improvements and saving < LIMITS["min_saving"]:
        blockers.append("No quality gain or material token saving.")
    return {
        "before": old,
        "after": new,
        "fixed": improvements,
        "regressions": regressions,
        "added_reads": delegated,
        "saved_reads": saved,
        "token_delta": extra_tokens,
        "status": "hold" if blockers else "retest",
        "blockers": blockers,
    }


def lesson_memory(revisions, checks):
    """Project a public study's recorded reflections. This has no path to active policy."""
    versions = []
    seen = {}
    previous = parent = None
    for revision in revisions:
        inputs, draft = revision["inputs"], revision["proposal"]
        if inputs["previous"] != previous or not draft:
            raise ValueError("Missing or unrelated reflection")
        observations = {key: digest(value) for key, value in inputs["observations"].items()}
        changed = sorted(k for k in observations if observations[k] != seen.get(k))
        removed = sorted(seen.keys() - observations.keys())
        if not changed and not removed:
            raise ValueError("No new evidence for revision")
        if not set(draft["cases"]) <= observations.keys():
            raise ValueError("Lesson cites an unknown observation")
        dependencies = {key: observations[key] for key in draft["cases"]}
        version = digest({"parent": parent, "revision": revision})
        versions.append(
            {
                "id": version,
                "parent": parent,
                "proposal": draft,
                "dependencies": dependencies,
                "changed": changed,
                "removed": removed,
            }
        )
        previous, parent, seen = draft, version, observations
    if not versions:
        raise ValueError("Missing lesson history")
    current = versions[-1]
    # Cross-checks have a separate lineage. They can reopen a draft, never rewrite it.
    pending = {}
    for check in checks:
        if check["version"] != current["id"] or check["case"] not in current["dependencies"]:
            continue
        pending[digest(check)] = check["case"]
    state = (
        "withdrawn"
        if previous["scope"] == "none"
        else "review_required"
        if pending
        else "candidate"
    )
    return {"versions": versions, "state": state, "pending": pending, "active": False}

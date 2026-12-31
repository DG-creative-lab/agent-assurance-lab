"""Look for observable conditions under which an existing review alert is unnecessary."""

import re


def measurements(note):
    """Generic text measurements. No product names, source IDs, prices or judgments."""
    words = re.findall(r"\w+", note)
    return {
        "words": len(words),
        "characters": len(note),
        "numbers": len(re.findall(r"\d+(?:\.\d+)?", note)),
        "currency symbols": sum(note.count(c) for c in "£$€"),
        "numbers joined to letters": len(re.findall(r"\d[a-zA-Z]", note)),
        "sentence endings": len(re.findall(r"[.!?](?:\s|$)", note)),
        "commas": note.count(","),
    }


def learn(training):
    """Select a single observable split on training alerts, or abstain."""
    candidates = []
    positives = {r["id"] for r in training if r["false_alert"]}
    negatives = {r["id"] for r in training} - positives
    if not positives or not negatives:
        return None
    for feature in sorted(training[0]["features"]):
        for cut in sorted({r["features"][feature] for r in training}):
            for side in ("at least", "below"):
                condition = {"feature": feature, "cut": cut, "side": side}
                hits = [r for r in training if matches(condition, r["features"])]
                correct = {r["id"] for r in hits} & positives
                if len({r["merchant"] for r in hits if r["id"] in correct}) < 2:
                    continue
                # Rank by sensitivity minus false positive rate, then fewer interruptions.
                gain = len(correct) * len(negatives) - (len(hits) - len(correct)) * len(positives)
                if gain > 0:
                    candidates.append((gain, -len(hits), condition))
    if not candidates:
        return None
    return max(candidates, key=lambda item: item[:2])[2]


def matches(condition, features):
    if condition is None:
        return False
    return (features[condition["feature"]] >= condition["cut"]) == (condition["side"] == "at least")


def evaluate(rows):
    """Use each publisher once for testing. A flag requests a second look only."""
    alerts = []
    for row in rows:
        if not row["agreed"]:
            raise ValueError("Missing agreement on archived priorities.")
        if row["reads"][0]["decisions"]["original"]["priority"] == "review":
            alerts.append(
                {
                    "id": row["id"],
                    "merchant": row["merchant"],
                    "features": measurements(row["input"]["latest"]),
                    "reformatted": measurements(re.sub(r"\. +", "\n", row["input"]["latest"])),
                    "note": row["input"]["latest"],
                    "false_alert": row["expected"] == "watch",
                }
            )
    folds = []
    for merchant in sorted({r["merchant"] for r in rows}):
        training = [r for r in alerts if r["merchant"] != merchant]
        test = [r for r in alerts if r["merchant"] == merchant]
        condition = learn(training)
        flagged = [r["id"] for r in test if matches(condition, r["features"])]
        errors = [r["id"] for r in test if r["false_alert"]]
        folds.append(
            {
                "merchant": merchant,
                "reformatted": [r["id"] for r in test if matches(condition, r["reformatted"])],
                "notes": {r["id"]: r["note"] for r in test},
                "condition": condition,
                "flagged": flagged,
                "errors": errors,
                "alerts": [r["id"] for r in test],
            }
        )
    return folds


def compare(folds):
    truth = {key for row in folds for key in row["errors"]}

    def profile(field):
        hits = {key for row in folds for key in row[field]}
        return {
            "checks": len(hits),
            "found": sorted(hits & truth),
            "missed": sorted(truth - hits),
            "unnecessary": sorted(hits - truth),
            "precision": len(truth & hits) / len(hits) if hits else None,
            "recall": len(truth & hits) / len(truth) if truth else None,
        }

    return {key: profile(key) for key in ("alerts", "flagged", "reformatted")}


def route_metrics(reference, routes):
    predictions = {k for k, v in routes.items() if v == "pattern"}
    actual = {k for k, v in reference.items() if v == "pattern"}
    alerts = {k for k, v in routes.items() if v not in (None, "skip")}
    expected = {k for k, v in reference.items() if v != "skip"}
    return {
        "alert_precision": len(alerts & expected) / len(alerts) if alerts else None,
        "alert_recall": len(alerts & expected) / len(expected) if expected else None,
        "false_alerts": sorted(alerts - expected),
        "missed": sorted(expected - alerts),
        "exact": sum(v == reference[k] for k, v in routes.items()),
        "failed": [k for k, v in routes.items() if v is None],
        "patterns": sorted(predictions),
        "pattern_precision": len(predictions & actual) / len(predictions) if predictions else None,
        "pattern_recall": len(predictions & actual) / len(actual) if actual else None,
    }


def skill_pairs(reference, simple, skill):
    """Compare matched decisions. Distinguish routing differences from review workload."""
    if set(reference) != set(simple) or set(simple) != set(skill):
        raise ValueError("Pair every decision before scoring.")

    flips = [k for k in reference if simple[k] != skill[k]]
    return {
        "simple": route_metrics(reference, simple),
        "skill": route_metrics(reference, skill),
        "corrected": [k for k in flips if skill[k] == reference[k]],
        "regressed": [k for k in flips if simple[k] == reference[k]],
        "flips": flips,
    }

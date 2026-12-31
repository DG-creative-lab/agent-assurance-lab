"""Turn paired investigations into reviewable failures without exposing labels to the reader."""

from . import falsification as checks


def diagnose(row, case, target):
    issues = []
    if row["finding"] == "failed":
        issues.append("Invalid read")
    if row["route"] is False and row["action"] != "failed":
        if row["action"] == "stop":
            issues.append("Missed lookup")
        elif target["action"] == "stop":
            issues.append("Unnecessary lookup")
        else:
            issues.append("Wrong source")
    if row["answer"] is False and row["finding"] != "failed":
        if row["finding"] in checks.POLARITIES:
            issues.append("Wrong firm answer")
        elif row["finding"] == "ask":
            issues.append("Unnecessary question")
        elif target["verdict"] == "ask":
            issues.append("Missed question")
        elif row["route"] is False:
            issues.append("Unresolved after source choice")
        else:
            issues.append("Avoidable uncertainty")
    quote = row["decision"]["quote"] if row["decision"] else ""
    missing = [term for term in case["anchors"] if term.casefold() not in quote.casefold()]
    return {**row, "issues": issues, "missing": missing}


def score(rows, targets):
    result = checks.metrics(rows, targets)
    # No forced prediction in either arm of the instruction comparison.
    result.pop("refuted")
    return {
        **result,
        "complete_quotes": sum(not r["missing"] for r in rows),
        "unnecessary_questions": sum("Unnecessary question" in r["issues"] for r in rows),
        "missed_questions": sum(
            targets[r["id"]]["verdict"] == "ask" and r["finding"] != "ask" for r in rows
        ),
    }


def compare(rows, cases):
    changes = checks.compare(rows, "ordinary", "falsify")
    wins = set(changes["corrected"])
    repeated = [key for key in cases if (key, 1) in wins and (key, 2) in wins]
    merchants = sorted({cases[key] for key in repeated})
    return {
        **changes,
        "repeated": repeated,
        "merchants": merchants,
        "retest": len(merchants) >= 2 and not changes["regressed"],
    }


def review_queue(rows):
    """Keep case, failure and method together. Repeats do not create new cases."""
    events = {}
    for row in rows:
        for issue in row["issues"]:
            event = events.setdefault((row["id"], issue), {"ordinary": [], "falsify": []})
            event[row["arm"]].append(row["round"])
    return [
        {
            "id": key,
            "issue": issue,
            "rounds": rounds,
            "persistent": all(set(indices) == {1, 2} for indices in rounds.values()),
        }
        for (key, issue), rounds in events.items()
    ]

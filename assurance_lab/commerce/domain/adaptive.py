"""One remaining authorised note. Never expose a reference or the other endpoint to a decision."""

from .falsification import VERDICTS, anchored

ACTIONS = ("stop", "open")


def visible(case, sources, extended=False):
    keys = [case["start"], case["first"]]
    if extended:
        keys.append(case["second"])
    notes = {
        key: sources[ref]["text"]
        for key, ref in zip(("initial", "first", "second"), keys, strict=False)
    }
    if len({s.strip().casefold() for s in notes.values()}) != len(keys):
        raise ValueError("Duplicate evidence.")
    return {"claim": case["claim"], "market": case["market"], "notes": notes}


def offer(case, sources):
    return {**visible(case, sources), "offered_title": sources[case["second"]]["title"]}


def _fields(result, keys):
    return (
        isinstance(result, dict)
        and set(result) == set(keys)
        and all(
            isinstance(value, str) and value.strip() and len(value) <= 400
            for value in result.values()
        )
    )


def valid_choice(state, result):
    return (
        "offered_title" in state
        and "second" not in state["notes"]
        and _fields(result, ("action", "reason"))
        and result["action"] in ACTIONS
    )


def valid_answer(state, result):
    return (
        _fields(result, ("finding", "reason", "source", "quote"))
        and result["finding"] in VERDICTS
        and result["source"] in state["notes"]
        and anchored(result["quote"], state["notes"][result["source"]])
    )


def references(panel, reviews):
    cases = panel["cases"]
    ids = {c["id"] for c in cases}
    if (
        len(cases) != 16
        or len(ids) != 16
        or set(reviews) != {"x", "y"}
        or any(set(r) != ids for r in reviews.values())
    ):
        raise ValueError("Expected two blind reviews for each case.")
    answer = {}
    publishers = {"fresh": set(), "replay": set()}
    for c in cases:
        key = c["id"]
        visible(c, panel["sources"], True)
        for name in ("start", "first", "second"):
            publishers[c["split"]].add(panel["sources"][c[name]]["merchant"])
        rows = [r[key] for r in reviews.values()]
        for row in rows:
            if row["before"]["action"] not in ACTIONS or any(
                row[step]["finding"] not in VERDICTS for step in ("before", "after")
            ):
                raise ValueError("Unknown reviewer label.")
        a, b = rows

        def agreed(step, field, a=a, b=b):
            return a[step][field] if a[step][field] == b[step][field] else None

        answer[key] = {
            "action": agreed("before", "action"),
            "before": agreed("before", "finding"),
            "after": agreed("after", "finding"),
        }
    if publishers["fresh"] & publishers["replay"]:
        raise ValueError("Revisited publisher in fresh cases.")
    return answer


STRATEGIES = ("stop", "adaptive", "always", "uncertain")


def path(row, strategy):
    """Read only the measurements this strategy would have consumed."""
    if strategy == "stop":
        return ["before"]
    if strategy == "always":
        return ["after"]
    if strategy == "uncertain":
        return (
            ["before", "after"]
            if row["before"] and row["before"]["finding"] == "insufficient"
            else ["before"]
        )
    if strategy != "adaptive":
        raise ValueError("Unknown policy.")
    if not row["choice"]:
        return ["choice"]
    return ["choice", "after" if row["choice"]["action"] == "open" else "before"]


def assess(row, strategy, target):
    steps = path(row, strategy)
    stage = steps[-1]
    action = {"after": "open", "before": "stop", "choice": "failed"}[stage]
    response = row[stage] if stage != "choice" else None
    finding = response["finding"] if response else "failed"
    expected = target["after"]
    route = action == target["action"] if target["action"] else None
    answer = finding == expected if expected else None
    visible = target.get(stage)
    return {
        "id": row["id"],
        "round": row["round"],
        "action": action,
        "finding": finding,
        "route": route,
        "answer": answer,
        "passed": route and answer if None not in (route, answer) else None,
        "visible_match": finding == visible if visible else (False if stage == "choice" else None),
        "cited_second": bool(response and response["source"] == "second"),
        "premature": finding == "ask" and expected not in (None, "ask"),
        "delayed": finding == "ask"
        and target["before"] == "ask"
        and target["action"] == "stop"
        and action == "open",
        "missed_question": expected == "ask" and finding != "ask",
        "steps": steps,
    }


def scores(results, targets):
    from .falsification import metrics

    expected = {k: {"action": v["action"], "verdict": v["after"]} for k, v in targets.items()}
    stats = metrics(results, expected)
    stats.pop("refuted")
    return {
        **stats,
        "stage_correct": sum(r["visible_match"] is True for r in results),
        "stage_judged": sum(r["visible_match"] is not None for r in results),
        **{
            key: sum(r[key] for r in results)
            for key in ("premature", "delayed", "missed_question", "cited_second")
        },
        "unsupported": sum(
            r["visible_match"] is False and r["finding"] in ("supports", "contradicts")
            for r in results
        ),
    }


def differences(rows):
    corrected, regressed, skipped = [], [], []
    for row in rows:
        old, chosen, full = (row["paths"][key] for key in ("stop", "adaptive", "always"))
        key = (row["id"], row["round"])
        if old["answer"] is False and chosen["answer"] is True:
            corrected.append(key)
        if old["answer"] is True and chosen["answer"] is False:
            regressed.append(key)
        if chosen["action"] == "stop" and chosen["answer"] is False and full["answer"] is True:
            skipped.append(key)
    return {"corrected": corrected, "regressed": regressed, "missed_recoveries": skipped}

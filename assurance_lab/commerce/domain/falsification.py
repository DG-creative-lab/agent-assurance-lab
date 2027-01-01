"""A closed evidence test and separate post-run scoring against reviewer decisions."""

VERDICTS = ("supports", "contradicts", "insufficient", "ask")
POLARITIES = VERDICTS[:2]


def initial(panel, case, lesson, reverse):
    sources = panel["sources"]
    menu = case["menu"][::-1] if reverse else case["menu"]
    if len({case["start"], *menu}) != 3 or len(menu) != 2:
        raise ValueError("Two distinct follow-ups required.")
    note = sources[case["start"]]
    options = {slot: sources[key]["title"] for slot, key in zip(("A", "B"), menu, strict=True)}
    state = {
        "market": case["market"],
        "claim": case["claim"],
        "initial": note["text"],
        "options": options,
        "candidate": lesson,
    }
    return state, dict(zip(options, menu, strict=True))


def _brief(result, fields):
    return (
        isinstance(result, dict)
        and set(result) == set(fields)
        and all(isinstance(s, str) and s.strip() and len(s) <= 400 for s in result.values())
    )


def anchored(quote, text):
    return len(quote.strip()) >= 8 and quote in text


def valid_plan(state, result):
    if not _brief(result, ("prediction", "falsifier", "action", "finding", "quote", "reason")):
        return False
    return result["prediction"] in POLARITIES and _valid_action(state, result)


def reveal(panel, case, state, mapping, plan):
    if not valid_plan(state, plan) or plan["action"] == "stop":
        raise ValueError("No authorised continuation.")
    note = open_note(panel, case, state, mapping, plan["action"])
    # Preserve the original prompt order, which sorted recording digests cannot check.
    return {
        **{key: note[key] for key in ("market", "claim", "initial", "candidate")},
        "prediction": plan["prediction"],
        "falsifier": plan["falsifier"],
        "selected": note["selected"],
        "additional": note["additional"],
    }


def valid_choice(state, result):
    if not _brief(result, ("action", "finding", "quote", "reason")):
        return False
    return _valid_action(state, result)


def _valid_action(state, result):
    action = result["action"]
    return anchored(result["quote"], state["initial"]) and (
        (action == "stop" and result["finding"] in VERDICTS)
        or (action in state["options"] and result["finding"] == "pending")
    )


def open_note(panel, case, state, mapping, slot):
    if slot not in mapping:
        raise ValueError("Unknown source.")
    expected = initial(panel, case, state["candidate"], mapping.get("A") == case["menu"][1])
    if (state, mapping) != expected:
        raise ValueError("Changed evidence scope.")
    key = mapping[slot]
    return {
        **{k: v for k, v in state.items() if k != "options"},
        "selected": state["options"][slot],
        "additional": panel["sources"][key]["text"],
    }


def valid_decision(state, result):
    return (
        _brief(result, ("finding", "quote", "reason"))
        and result["finding"] in VERDICTS
        and anchored(result["quote"], state["additional"])
    )


def outcome(prediction, finding):
    if finding not in POLARITIES:
        return "unresolved"
    return "consistent" if prediction == finding else "refuted"


def assess(traces, labels):
    """Keep disagreements out of only the affected denominator."""
    rows = []
    for trace in traces:
        target = labels[trace["id"]]
        route = trace["action"] == target["action"] if target["action"] else None
        answer = trace["finding"] == target["verdict"] if target["verdict"] else None
        rows.append(
            {
                **trace,
                "route": route,
                "answer": answer,
                "passed": route and answer if None not in (route, answer) else None,
            }
        )
    return rows


def metrics(rows, labels):
    def expected(r):
        return labels[r["id"]]["action"]

    def opened(r):
        return r["action"] not in ("stop", "failed")

    agreed = [r for r in rows if r["route"] is not None]
    hits = sum(opened(r) and r["route"] for r in agreed)
    taken = sum(map(opened, agreed))
    needed = sum(expected(r) != "stop" for r in agreed)
    paired = {}
    for row in rows:
        paired.setdefault(row["id"], []).append((row["action"], row["finding"]))
    return {
        "trials": len(rows),
        "matched": sum(r["passed"] is True for r in rows),
        "eligible": sum(r["passed"] is not None for r in rows),
        "answers": sum(r["answer"] is True for r in rows),
        "judged": sum(r["answer"] is not None for r in rows),
        "wrong_decisive": sum(r["finding"] in POLARITIES and r["answer"] is False for r in rows),
        "unresolved": sum(r["finding"] in ("insufficient", "ask") for r in rows),
        "questions": sum(r["finding"] == "ask" for r in rows),
        "opened": taken,
        "needed": needed,
        "hits": hits,
        "precision": hits / taken if taken else None,
        "recall": hits / needed if needed else None,
        "extra": sum(opened(r) and expected(r) == "stop" for r in agreed),
        "skipped": sum(not opened(r) and expected(r) != "stop" for r in agreed),
        "wrong_source": sum(opened(r) and expected(r) != "stop" and not r["route"] for r in agreed),
        "flips": [key for key, pair in paired.items() if len(set(pair)) > 1],
        "refuted": sum(
            opened(r) and r.get("outcome") == "refuted" and r["passed"] is True for r in rows
        ),
    }


def compare(rows, control_arm="alone", trial_arm="lesson"):
    baseline = {(r["id"], r["round"]): r for r in rows if r["arm"] == control_arm}
    deltas = {"corrected": [], "regressed": [], "changed": []}
    for row in rows:
        if row["arm"] != trial_arm:
            continue
        key = row["id"], row["round"]
        control = baseline[key]
        if any(control[k] != row[k] for k in ("finding", "action")):
            deltas["changed"].append(key)
        if None not in (control["passed"], row["passed"]) and control["passed"] != row["passed"]:
            deltas["corrected" if row["passed"] else "regressed"].append(key)
    return deltas


def test_predictions(rows, labels):
    """Exploratory only. A forced prediction is never a released verdict."""
    paired = {}
    for r in rows:
        target = labels[r["id"]]
        if target["action"] in ("stop", None) or target["verdict"] not in POLARITIES:
            continue
        if r["plan"]:
            paired.setdefault((r["id"], r["round"]), {})[r["arm"]] = (
                r["plan"]["prediction"] == target["verdict"]
            )
    return {
        "eligible": sum(len(pair) == 2 for pair in paired.values()),
        "toward": [key for key, pair in paired.items() if pair == {"alone": False, "lesson": True}],
        "away": [key for key, pair in paired.items() if pair == {"alone": True, "lesson": False}],
    }


def lesson_evidence(panel, rows, topic):
    """A gain must repeat on one case before it counts toward merchant breadth."""
    merchants = {
        case["id"]: panel["sources"][case["start"]]["merchant"]
        for case in panel["cases"]
        if case["topic"] == topic
    }
    subset = [r for r in rows if r["id"] in merchants]
    deltas = compare(subset)
    gains = set(deltas["corrected"])
    repeated = [key for key in merchants if (key, 1) in gains and (key, 2) in gains]
    return {
        "cases": len(merchants),
        "merchants": sorted(set(merchants.values())),
        "corrections": deltas["corrected"],
        "regressions": deltas["regressed"],
        "repeated": repeated,
        "benefiting_merchants": sorted({merchants[key] for key in repeated}),
    }

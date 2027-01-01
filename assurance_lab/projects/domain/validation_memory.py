"""Project-local learning from checks. A draft label never authorises a fact."""

import json
from collections import Counter
from hashlib import sha256

from . import find, key, now, text
from .observations import superseded


def digest(*items):
    return sha256(json.dumps(items, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def stamp(project, claim, result):
    """Ignore unrelated file counts. Bind the scoped claim and all relevant dependencies."""
    clean = {k: v.strip() for k, v in claim.items()}
    for field in ("product", "market"):
        clean[field] = clean[field].casefold()
    return digest(
        project.tenant_id,
        project.project_id,
        clean,
        {k: v for k, v in result.items() if k not in {"checked", "excluded"}},
    )


def decision(result):
    return "ask_" + result["missing"] if result["action"] == "ask" else result["action"]


def compact(cases, notes):
    """Latest judgement per case. Multiple case IDs cannot multiply a regression."""
    by_id = {case["id"]: case for case in cases}
    latest = {note["case"]: note for note in notes}
    groups = {}
    for case_id, note in latest.items():
        case = by_id[case_id]
        if note["expected"] != "withdraw":
            groups.setdefault(case["stamp"], []).append(note)
    hints = {}
    for signature, group in groups.items():
        choices = {n["expected"] for n in group}
        expected = next(iter(choices)) if len(choices) == 1 else None
        original = by_id[group[0]["case"]]["decision"]
        status = (
            "disputed" if expected is None else "agreed" if expected == original else "challenged"
        )
        hints[signature] = {"status": status, "expected": expected, "cases": len(group)}
    return hints


def observation(state, item_id):
    item = find(state["artefacts"], item_id)
    if superseded(state, item_id):
        raise ValueError("Choose the corrected observation.")
    if item["kind"] != "investigation":
        raise ValueError("Choose a recorded observation.")
    return item


def remember(state, actor, payload, result, signature):
    if not signature or payload["stamp"] != signature:
        raise ValueError("Check the current sources again before saving.")
    claim = {k: v.strip() for k, v in payload["claim"].items()}
    prediction = text(payload["prediction"], 600, blank=True).strip()
    baseline = payload["observation"]
    if baseline is not None:
        item = observation(state, baseline)
        if item["data"]["capture"]["market"].strip().casefold() != claim["market"].casefold():
            raise ValueError("Choose an observation in this market.")
        if not prediction:
            raise ValueError("Record a prediction before linking an observation.")
    cases = state.setdefault("validation_cases", [])
    if len(cases) >= 100:
        raise ValueError("This local pilot supports 100 saved checks per project.")
    if any(
        c["stamp"] == signature and c["observation"] == baseline and c["prediction"] == prediction
        for c in cases
    ):
        raise ValueError("Already in validation memory. Add feedback to the existing check.")
    case = {
        "id": key(),
        "actor": actor,
        "settings_revision": state["settings_revision"],
        "created": now(),
        "revision": state["revision"],
        "claim": claim,
        "stamp": signature,
        "result": result,
        "decision": decision(result),
        "observation": baseline,
        "prediction": prediction,
    }
    cases.append(case)
    return case["id"]


def annotate(state, actor, payload, choices):
    case = find(state.get("validation_cases", []), payload["case"])
    expected = payload["expected"]
    reason = text(payload["reason"], 600).strip()
    if expected != "withdraw" and expected not in choices:
        raise ValueError("Choose an expected decision.")
    retest = payload["retest"]
    outcome = payload["outcome"]
    if retest is not None:
        item = observation(state, retest)
        if (
            not case["observation"]
            or item["parent"] != case["observation"]
            or item["created"] <= case["created"]
            or item["data"]["capture"]["market"].strip().casefold()
            != case["claim"]["market"].casefold()
            or item["data"]["capture"]["captured"]
            < observation(state, case["observation"])["data"]["capture"]["captured"]
        ):
            raise ValueError("Select a later retest of the linked observation in the same market.")
        if outcome not in ("consistent", "inconsistent", "unclear") or expected == "withdraw":
            raise ValueError("Record how the retest relates to the prediction.")
    elif outcome is not None:
        raise ValueError("An outcome needs a retest.")
    state.setdefault("validation_notes", []).append(
        {
            "id": key(),
            "actor": actor,
            "settings_revision": state["settings_revision"],
            "created": now(),
            "case": case["id"],
            "expected": expected,
            "reason": reason,
            "retest": retest,
            "outcome": outcome,
        }
    )
    return case["id"]


def replay(project, state, check):
    """Re-evaluate first. Only consult provisional labels after computing each decision."""
    cases = state.get("validation_cases", [])
    notes = state.get("validation_notes", [])
    hints = compact(cases, notes)
    latest = {note["case"]: note["expected"] for note in notes}
    current = {}
    regressions = {}
    statuses = {}
    for case in cases:
        signature = case["stamp"]
        if signature not in current:
            claim = case["claim"]
            result = check(claim, len(state["files"]), state["files"])
            current[signature] = (stamp(project, claim, result) == signature, decision(result))
        fresh, action = current[signature]
        hint = hints.get(signature) if fresh else None
        statuses[case["id"]] = {"fresh": fresh, "current": action, "hint": hint}
        if hint and hint["status"] == "challenged" and latest.get(case["id"]) == hint["expected"]:
            regressions[signature] = {
                "field": case["claim"]["field"],
                "actual": action,
                "expected": hint["expected"],
                "case": case["id"],
            }
    # Simulate a proposed change only against distinct current labels. Report collateral errors.
    labelled = {}
    for case in cases:
        info = statuses[case["id"]]
        hint = info["hint"]
        if hint and hint["expected"]:
            labelled[case["stamp"]] = (case["claim"]["field"], info["current"], hint["expected"])
    counts = Counter((row["field"], row["actual"], row["expected"]) for row in regressions.values())
    return {
        "statuses": statuses,
        "regressions": list(regressions.values()),
        "patterns": [
            {
                "field": f,
                "actual": a,
                "expected": e,
                "count": n,
                "regressions": sum(
                    1
                    for field, actual, target in labelled.values()
                    if (field, actual, target) == (f, a, a)
                ),
                "other": sum(
                    1
                    for field, actual, target in labelled.values()
                    if (field, actual) == (f, a) and target not in (a, e)
                ),
            }
            for (f, a, e), n in counts.most_common()
        ],
    }

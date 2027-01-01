"""Pair combined stop answers and continuation choices with frozen expanded readings."""

import json
from copy import deepcopy
from dataclasses import asdict

from ..domain import acquisition_cost as policy
from ..domain import adaptive
from ..domain.challenges import fingerprint
from ..domain.cost_projection import CostDefinition
from ..ports import StudyReader
from . import adaptive as prior
from . import generalisation as study
from .authority import RECORDING as SEARCH_RECORDING
from .authority import shape
from .failures import COMMON

MODEL = prior.MODEL
ARMS = ("combined", "local", "search")
PROMPT = (
    COMMON
    + """
Return an answer based solely on the currently visible notes, including the key of the quoted note. Separately choose open only if the offered note could resolve a material gap, otherwise stop. Give a brief reason for this choice. The title is never evidence. The answer must stand on its own even if another lookup fails."""
)
COST = """ Consider the estimated extra cost and delay given for this optional lookup. Prefer stopping when the expected improvement is small relative to the cost. Preserve accuracy and never guess to save money."""


def schema(state):
    return shape(answer=prior.schema(state), choice=prior.CHOICE)


def binding(panel, reviews, control, searches, definition: CostDefinition):
    if fingerprint(searches) != SEARCH_RECORDING:
        raise ValueError("Unexpected acquisition measurements.")
    prior.replay(panel, reviews, control)
    return {
        "version": "cost-study/v1",
        "model": MODEL,
        "limit": definition.limit,
        "control": prior.RECORDING,
        "searches": SEARCH_RECORDING,
        "rates": asdict(definition.simulation.rates),
        "local": asdict(definition.simulation.saved),
        "search": definition.simulation.rates.web_quote(searches["calls"]),
        "prompt": fingerprint([PROMPT, COST]),
        "schema": fingerprint(schema(adaptive.offer(panel["cases"][0], panel["sources"]))),
        "schedule": "16 existing cases x 2 passes x 3 combined calls. Rotate arms and reverse case and arm order on pass two. 650 tokens. Reuse matching expanded answers.",
        "criteria": "Compare combined vs separate, then cost cue vs combined. Report action and full verdict on success, visible verdict and unsupported claims on failure. Preserve stage labels. Invalid reads fail. Test missing, over-budget and post-request outage without retries. Report actual and projected usage separately. No release.",
    }


def execute(panel, protocol, invoke):
    for n in (1, 2):
        cases = list(enumerate(panel["cases"]))
        for i, c in cases if n == 1 else reversed(cases):
            order = ARMS[i % 3 :] + ARMS[: i % 3]
            for arm in order if n == 1 else reversed(order):
                request(panel, c, n, arm, protocol, invoke)


def request(panel, c, n, arm, protocol, invoke):
    state = adaptive.offer(c, panel["sources"])
    prompt = PROMPT
    if arm != "combined":
        quote = protocol[arm]
        state["estimated_lookup"] = {
            "usd": quote["micro_usd"] / 1000000,
            "milliseconds": quote["ms"],
        }
        prompt += COST
    return invoke(
        f"pass-{n}", c["id"], arm, prompt, state, schema(state), policy.valid_assessment, 650
    )


def _verified_schedule(panel, protocol, control, definition):
    """Bind the exact reader arguments to the historical schedules before use."""
    requests = {}
    scheduled = []
    answers = {(c["case"], c["stage"], c["arm"]): c["result"] for c in control["calls"]}

    def capture(stage, case, arm, prompt, state, schema, valid, tokens):
        key = case, stage, arm
        if key in requests:
            raise ValueError("Duplicate cost study request.")
        # The legacy per-call digest sorts keys. Preserve the actual reader argument order.
        requests[key] = json.dumps([prompt, state, schema, tokens], allow_nan=False)
        if key in answers:
            return answers[key]
        scheduled.append((key, valid))

    prior.execute(panel, capture)
    execute(panel, protocol, capture)
    if fingerprint(list(requests.items())) != definition.ordered_requests:
        raise ValueError("Changed cost study request order or content.")

    def schedule(invoke):
        for key, valid in scheduled:
            case, stage, arm = key
            prompt, state, schema, tokens = json.loads(requests[key])
            invoke(stage, case, arm, prompt, state, schema, valid, tokens)

    return schedule, requests


def run(panel, reviews, control, searches, definition, model: StudyReader, measure, record):
    protocol = binding(panel, reviews, control, searches, definition)
    schedule, _ = _verified_schedule(panel, protocol, control, definition)
    return study.record_study(
        protocol,
        definition.protocol,
        schedule,
        definition.limit,
        model,
        measure,
        record,
    )


def investigate(case, sources, method, offer, read, fetch, reserve, check):
    """Perform a bounded investigation. Only fetch can supply the next scoped note."""
    if method not in policy.METHODS:
        raise ValueError("Unknown investigation strategy.")
    check()
    scope = fingerprint([case, sources, offer])
    preliminary = None

    def guard():
        check()
        if fingerprint([case, sources, offer]) != scope:
            raise ValueError("Changed investigation scope.")

    def complete(action, status, answer, choice=None):
        guard()
        return {
            "action": action,
            "status": status,
            "answer": answer,
            "choice": choice,
            "initial_answer": preliminary if action == "open" else None,
        }

    def checked_read(arm, state):
        snapshot = fingerprint(state)
        result = read(arm, state)
        guard()
        if fingerprint(state) != snapshot:
            raise ValueError("Changed decision input.")
        return deepcopy(result)

    def terminal(extended):
        guard()
        state = adaptive.visible(case, sources, extended)
        result = checked_read("after" if extended else "before", state)
        if adaptive.valid_answer(state, result):
            return result
        return None

    denied = policy.blocked(offer)
    if denied or method == "stop":
        return complete("stop", denied or "stopped", terminal(False))
    state = adaptive.offer(case, sources)
    if method == "always":
        choice = {"action": "open", "reason": "Always acquire the additional note."}
    elif method == "uncertain":
        preliminary = terminal(False)
        if not preliminary:
            return complete("failed", "invalid", None)
        choice = {
            "action": "open" if preliminary["finding"] == "insufficient" else "stop",
            "reason": "Continue only if the first reading is inconclusive.",
        }
    elif method == "separate":
        choice = checked_read("choice", state)
    else:
        arm = "combined"
        if method == "priced":
            arm = "local" if offer["micro_usd"] == 0 else "search"
            state["estimated_lookup"] = {
                "usd": offer["micro_usd"] / 1000000,
                "milliseconds": offer["ms"],
            }
        assessment = checked_read(arm, state)
        if not policy.valid_assessment(state, assessment):
            return complete("failed", "invalid", None)
        preliminary = assessment["answer"]
        choice = assessment["choice"]
    if not adaptive.valid_choice(state, choice):
        return complete("failed", "invalid", None)
    if choice["action"] == "stop":
        return complete("stop", "stopped", preliminary or terminal(False), choice)
    guard()
    adaptive.visible(case, sources, True)  # Reject duplicate archive notes before reservation.
    reserve(offer["micro_usd"])
    guard()
    try:
        note = fetch(case["second"])
    except TimeoutError:
        guard()
        return complete("open", "timeout", policy.fallback(preliminary or terminal(False)), choice)
    guard()
    if note != sources[case["second"]]:
        raise ValueError("Unverified merchant note.")
    return complete("open", "opened", terminal(True), choice)


def path(case, sources, n, method, condition, protocol, index):
    """Replay only the calls visited. Neither references nor future reads enter a decision."""
    quote = protocol["local" if condition == "saved" else "search"]
    offer = policy.scenario(condition, quote)
    used, reserved = [], []

    def read(arm, state):
        call = index[case["id"], f"pass-{n}", arm]
        if arm == "choice":
            spec = [prior.CHOOSE, state, prior.CHOICE, 400]
        elif arm in ("before", "after"):
            spec = [prior.ANSWER, state, prior.schema(state), 500]
        else:
            spec = [PROMPT if arm == "combined" else PROMPT + COST, state, schema(state), 650]
        if (
            fingerprint(spec) != call["input"]
            or json.dumps(spec, allow_nan=False) != call["ordered_input"]
        ):
            raise ValueError("No matching measurement for this state.")
        used.append(call)
        return call["result"]

    def reserve(amount):
        if reserved or amount > offer["budget"]:
            raise ValueError("Lookup limit exceeded.")
        reserved.append(amount)

    def fetch(ref):
        if not reserved or ref != case["second"]:
            raise ValueError("Unexpected lookup.")
        if condition == "timeout":
            raise TimeoutError
        return sources[ref]

    trace = investigate(case, sources, method, offer, read, fetch, reserve, lambda: None)
    return {
        **trace,
        "method": method,
        "id": case["id"],
        "round": n,
        "steps": [c["arm"] for c in used],
        "requests": len(used),
        "tokens": study.usage(used)["tokens"],
    }


def project(paths, index, simulation, quote):
    """Reprice fixed paths. Never substitute a hypothetical quote in a recorded prompt."""

    def price(row, lookup):
        calls = [index[row["id"], f"pass-{row['round']}", arm] for arm in row["steps"]]
        return {
            **row,
            "model_cost": sum(simulation.rates.model_price(c) for c in calls),
            "lookup_cost": lookup["micro_usd"] if row["action"] == "open" else 0,
            "ms": simulation.elapsed(calls, row["status"], lookup),
        }

    projected = {}
    for condition, splits in paths.items():
        lookup = asdict(simulation.saved) if condition == "saved" else quote
        projected[condition] = {
            split: [price(row, lookup) for row in rows] for split, rows in splits.items()
        }
    return projected


def assess(projected, targets, methods, evaluator):
    scenarios = {}
    for condition, splits in projected.items():
        scenarios[condition] = {}
        for split, traces in splits.items():
            rows = [policy.evaluate(r, targets[r["id"]], evaluator) for r in traces]
            scores = {
                method: policy.summarize([r for r in rows if r["method"] == method])
                for method in methods
            }
            scenarios[condition][split] = {"scores": scores, "rows": rows}
    return scenarios


def _paths(panel, protocol, original, index):
    return {
        condition: {
            split: [
                path(case, panel["sources"], n, method, condition, protocol, index)
                for case in panel["cases"]
                if case["split"] == split
                for n in (1, 2)
                for method in original.methods
            ]
            for split in ("fresh", "replay")
        }
        for condition in original.scenarios
    }


def replay(
    panel,
    reviews,
    control,
    searches,
    report,
    definition,
    *,
    timeout_ms=None,
    rates=None,
    overhead_ms_per_request=None,
    evaluator=None,
):
    original = definition.simulation
    simulation = original.project(
        timeout_ms=timeout_ms, rates=rates, overhead_ms_per_request=overhead_ms_per_request
    )
    protocol = binding(panel, reviews, control, searches, definition)
    schedule, requests = _verified_schedule(panel, protocol, control, definition)
    study.verify(
        report,
        protocol,
        definition.protocol,
        definition.recording,
        schedule,
    )
    index = {}
    for call in control["calls"] + report["calls"]:
        key = call["case"], call["stage"], call["arm"]
        index[key] = {**call, "ordered_input": requests[key]}
    paths = _paths(panel, protocol, original, index)
    targets = adaptive.references(panel, reviews)
    usage = study.usage(report["calls"])
    inputs = {
        "recording": definition.recording,
        "protocol": definition.protocol,
        "control": protocol["control"],
        "searches": protocol["searches"],
    }

    def projection(terms):
        quote = terms.rates.web_quote(searches["calls"])
        rows = project(paths, index, terms, quote)
        identity = fingerprint([inputs, asdict(terms), quote, rows])
        return identity, quote, rows

    def result(terms, quote, rows, rule):
        return {
            "panel": panel,
            "targets": targets,
            "scenarios": assess(rows, targets, terms.methods, rule),
            "quote": quote,
            "timeout_ms": terms.timeout_ms,
            "rates": asdict(terms.rates),
            "usage": {
                **usage,
                "model_cost": sum(terms.rates.model_price(c) for c in report["calls"]),
            },
            "release": "hold",
        }

    # Verify the complete legacy report even when requesting a different assessment.
    original_id, quote, rows = projection(original)
    data = result(original, quote, rows, definition.evaluator)
    if fingerprint(data) != definition.result:
        raise ValueError("Historical cost result differs from the published control.")
    original_assessment = fingerprint([original_id, definition.evaluator, definition.result])

    projection_id = original_id
    if simulation != original:
        projection_id, quote, rows = projection(simulation)
    rule = definition.evaluator if evaluator is None else evaluator
    assessment_id = original_assessment
    if simulation != original or rule != definition.evaluator:
        data = result(simulation, quote, rows, rule)
        assessment_id = fingerprint([projection_id, rule, fingerprint(data)])
    return {
        **data,
        "inputs": {
            **inputs,
            "model": protocol["model"],
            "offered_quote": protocol["search"],
            "measured": {
                **usage,
                "input_tokens": sum(c["input_tokens"] for c in report["calls"]),
                "output_tokens": sum(c["output_tokens"] for c in report["calls"]),
            },
        },
        "projection": {
            "id": projection_id,
            "original_id": original_id,
            "kind": "original" if simulation == original else "hypothetical",
            "assumptions": asdict(simulation),
        },
        "assessment": {
            "id": assessment_id,
            "original_id": original_assessment,
            "projection_id": projection_id,
            "evaluator": rule,
            "kind": "original" if assessment_id == original_assessment else "reassessment",
            "original_result": definition.result,
        },
    }

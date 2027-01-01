"""Pair combined stop answers and continuation choices with frozen expanded readings."""

from copy import deepcopy
from functools import partial

from ..domain import acquisition_cost as policy
from ..domain import adaptive
from ..domain.challenges import fingerprint
from ..ports import StudyReader
from . import adaptive as prior
from . import generalisation as study
from .authority import RECORDING as SEARCH_RECORDING
from .authority import shape
from .failures import COMMON

MODEL = prior.MODEL
ARMS = ("combined", "local", "search")
LIMIT = 96
PROTOCOL = "ff48231caf041a44949faf7949d39ccae38336cef7c0714b1291c14b221f168b"
RECORDING = "4cbb2b46bddd1d10303692ca6b71352c77e92ac07c2a782a7d5283a689538736"
PROMPT = (
    COMMON
    + """
Return an answer based solely on the currently visible notes, including the key of the quoted note. Separately choose open only if the offered note could resolve a material gap, otherwise stop. Give a brief reason for this choice. The title is never evidence. The answer must stand on its own even if another lookup fails."""
)
COST = """ Consider the estimated extra cost and delay given for this optional lookup. Prefer stopping when the expected improvement is small relative to the cost. Preserve accuracy and never guess to save money."""


def schema(state):
    return shape(answer=prior.schema(state), choice=prior.CHOICE)


def binding(panel, reviews, control, searches):
    if fingerprint(searches) != SEARCH_RECORDING:
        raise ValueError("Unexpected acquisition measurements.")
    prior.replay(panel, reviews, control)
    return {
        "version": "cost-study/v1",
        "model": MODEL,
        "limit": LIMIT,
        "control": prior.RECORDING,
        "searches": SEARCH_RECORDING,
        "rates": policy.RATES,
        "local": policy.LOCAL,
        "search": policy.web_quote(searches["calls"]),
        "prompt": fingerprint([PROMPT, COST]),
        "schema": fingerprint(schema(adaptive.offer(panel["cases"][0], panel["sources"]))),
        "schedule": "16 existing cases x 2 passes x 3 combined calls. Rotate arms and reverse case and arm order on pass two. 650 tokens. Reuse matching expanded answers.",
        "criteria": "Compare combined vs separate, then cost cue vs combined. Report action and full verdict on success, visible verdict and unsupported claims on failure. Preserve stage labels. Invalid reads fail. Test missing, over-budget and post-request outage without retries. Report actual and projected usage separately. No release.",
    }


def execute(panel, price, invoke):
    for n in (1, 2):
        cases = list(enumerate(panel["cases"]))
        for i, c in cases if n == 1 else reversed(cases):
            order = ARMS[i % 3 :] + ARMS[: i % 3]
            for arm in order if n == 1 else reversed(order):
                request(panel, c, n, arm, price, invoke)


def request(panel, c, n, arm, price, invoke):
    state = adaptive.offer(c, panel["sources"])
    prompt = PROMPT
    if arm != "combined":
        quote = policy.LOCAL if arm == "local" else price
        state["estimated_lookup"] = {
            "usd": quote["micro_usd"] / 1000000,
            "milliseconds": quote["ms"],
        }
        prompt += COST
    return invoke(
        f"pass-{n}", c["id"], arm, prompt, state, schema(state), policy.valid_assessment, 650
    )


def run(panel, reviews, control, searches, model: StudyReader, measure, record):
    protocol = binding(panel, reviews, control, searches)
    return study.record_study(
        protocol,
        PROTOCOL,
        partial(execute, panel, protocol["search"]),
        LIMIT,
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


def project(case, sources, n, method, condition, price, index):
    """Replay only the calls visited. Neither references nor future reads enter a decision."""
    offer = policy.scenario(condition, price)
    used, reserved = [], []

    def read(arm, state):
        call = index[case["id"], f"pass-{n}", arm]
        if arm == "choice":
            spec = [prior.CHOOSE, state, prior.CHOICE, 400]
        elif arm in ("before", "after"):
            spec = [prior.ANSWER, state, prior.schema(state), 500]
        else:
            spec = [PROMPT if arm == "combined" else PROMPT + COST, state, schema(state), 650]
        if fingerprint(spec) != call["input"]:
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
    delay = policy.TIMEOUT_MS if trace["status"] == "timeout" else offer["ms"]
    return {
        **trace,
        "method": method,
        "id": case["id"],
        "round": n,
        "steps": [c["arm"] for c in used],
        "requests": len(used),
        "tokens": study.usage(used)["tokens"],
        "model_cost": sum(policy.model_price(c) for c in used),
        "lookup_cost": sum(reserved),
        "ms": sum(c["ms"] for c in used) + (delay if reserved else 0),
    }


def replay(panel, reviews, control, searches, report):
    protocol = binding(panel, reviews, control, searches)
    price = protocol["search"]
    study.verify(report, protocol, PROTOCOL, RECORDING, partial(execute, panel, price))
    targets = adaptive.references(panel, reviews)
    index = {(c["case"], c["stage"], c["arm"]): c for c in control["calls"] + report["calls"]}
    scenarios = {}
    for condition in policy.SCENARIOS:
        scenarios[condition] = {}
        for split in ("fresh", "replay"):
            rows = [
                policy.evaluate(
                    project(case, panel["sources"], n, method, condition, price, index),
                    targets[case["id"]],
                )
                for case in panel["cases"]
                if case["split"] == split
                for n in (1, 2)
                for method in policy.METHODS
            ]
            scores = {
                method: policy.summarize([r for r in rows if r["method"] == method])
                for method in policy.METHODS
            }
            scenarios[condition][split] = {"scores": scores, "rows": rows}
    return {
        "panel": panel,
        "targets": targets,
        "scenarios": scenarios,
        "quote": price,
        "timeout_ms": policy.TIMEOUT_MS,
        "rates": policy.RATES,
        "usage": {
            **study.usage(report["calls"]),
            "model_cost": sum(policy.model_price(c) for c in report["calls"]),
        },
        "release": "hold",
    }

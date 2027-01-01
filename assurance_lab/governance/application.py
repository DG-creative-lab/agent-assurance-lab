"""One staged comparison. GEPA only proposes additions to the reviewed instruction."""

import json
from datetime import UTC, datetime
from hashlib import sha256

from .domain import LIMITS, PROTOCOL, decision, digest, metrics, nominate, validate_cases
from .ports import Optimise, Read, Record, Reflect, ReplayProfiles

BUDGET = 60


def revision(text):
    return sha256(text.encode()).hexdigest()


def _holdout_schedule(panel, winner):
    # Alternate request order to reduce systematic timing bias.
    for i, case in enumerate(panel):
        for arm in (winner, "baseline") if i % 2 else ("baseline", winner):
            yield arm, case


def compare(
    *,
    baseline,
    manual,
    cases,
    binding,
    read: Read,
    reflect: Reflect,
    optimise: Optimise,
    record: Record,
):
    validate_cases(cases)
    start = {
        "protocol": PROTOCOL,
        "limits": LIMITS,
        "budget": BUDGET,
        "binding": binding,
        "corpus": digest(cases),
        "started": datetime.now(UTC).isoformat(),
    }
    record("started", start)
    instructions = {"baseline": baseline, "manual": baseline + "\n" + manual}
    attempts, reflections = [], []
    cache = {}
    development = {case["id"]: case for split in ("train", "development") for case in cases[split]}

    def reserve(arm, key):
        if len(attempts) >= BUDGET:
            raise RuntimeError("Study budget exhausted.")
        request = {"request": len(attempts) + 1, "arm": arm, "id": key}
        record("reserved", request)
        attempts.append(request)
        return request

    def measure(arm, case):
        key = arm, case["id"]
        if key not in cache:
            request = reserve(*key)
            result, usage = read(instructions[arm], dict(case["input"]))
            assessment = result.get("assessment", {})
            row = {
                **request,
                **usage,
                "prediction": assessment.get("verdict", "failed"),
                "reason": assessment.get("reason"),
                "quote": assessment.get("quote"),
            }
            record("measured", row)
            cache[key] = row
        return cache[key]

    def evaluate(candidate, example):
        arm = next((k for k, v in instructions.items() if v == candidate), None)
        if arm is None or example not in development:
            raise ValueError("Unknown instruction or development case.")
        case = development[example]
        row = measure(arm, case)
        match = row["prediction"] == case["expected"]
        if case in cases["development"]:
            return float(match), {}
        return float(match), {
            **case["input"],
            "prediction": row["prediction"],
            "reason": row["reason"],
            "feedback": "correct" if match else "expected " + case["expected"],
        }

    def propose(prompt):
        if len(reflections) >= 2 or len(prompt) > 16000:
            raise RuntimeError("Reflection limit reached.")
        request = reserve("reflection", str(len(reflections) + 1))
        addition, usage = reflect(prompt)
        if not addition.strip() or len(addition) > 500:
            raise ValueError("Invalid proposal.")
        text = baseline + "\n" + addition.strip()
        name = next(
            (k for k, v in instructions.items() if v == text), f"gepa-{len(reflections) + 1}"
        )
        instructions[name] = text
        event = {**request, **usage, "proposal": name, "digest": revision(text)}
        record("proposed", event)
        reflections.append(event)
        return text

    search = optimise(
        evaluate,
        [c["id"] for c in cases["train"]],
        [c["id"] for c in cases["development"]],
        baseline,
        propose,
    )
    if not reflections:
        raise ValueError("No reflection was measured.")
    native = next(name for name, text in instructions.items() if text == search["policy"])
    dev = {arm: [measure(arm, c) for c in cases["development"]] for arm in instructions}
    scores = {arm: metrics(cases["development"], rows) for arm, rows in dev.items()}
    winner = nominate(scores)
    frozen = {
        "winner": winner,
        "instructions": instructions,
        "digests": {k: revision(v) for k, v in instructions.items()},
        "development": scores,
        "gepa_choice": native,
    }
    record("frozen", frozen)
    paired = {"baseline": [], winner: []}
    for arm, case in _holdout_schedule(cases["holdout"], winner):
        paired[arm].append(measure(arm, case))
    gate = decision(cases["holdout"], paired["baseline"], paired[winner], scores[winner])
    return {
        **start,
        **frozen,
        "gate": gate,
        "requests": len(attempts),
        "rows": list(cache.values()),
        "reflections": reflections,
        "finished": datetime.now(UTC).isoformat(),
    }


def replay(report, cases, binding, judge):
    """Recompute scores and gate from grounded rows, never from supplied aggregates."""
    validate_cases(cases)
    if (
        report["protocol"] != PROTOCOL
        or report["binding"] != binding
        or report["limits"] != LIMITS
        or report["budget"] != BUDGET
        or report["corpus"] != digest(cases)
    ):
        raise ValueError("Study binding, limits or panel changed.")
    instructions = report["instructions"]
    hashes = {k: revision(v) for k, v in instructions.items()}
    proposals = report["reflections"]
    if (
        report["digests"] != hashes
        or hashes["baseline"] != binding["digest"]
        or not 1 <= len(proposals) <= 2
        or any(p["arm"] != "reflection" or p["id"] != str(i) for i, p in enumerate(proposals, 1))
        or report["gepa_choice"] not in hashes
        or set(hashes) != {"baseline", "manual", *(p["proposal"] for p in proposals)}
        or any(p["digest"] != hashes[p["proposal"]] for p in proposals)
        or any(
            not text.startswith(instructions["baseline"] + "\n")
            for name, text in instructions.items()
            if name != "baseline"
        )
    ):
        raise ValueError("Skill revisions do not match.")
    rows = report["rows"]
    attempts = rows + proposals
    if any(
        type(row.get(k)) is not int or row[k] < (0 if k == "ms" else 1)
        for row in attempts
        for k in ("input_tokens", "output_tokens", "request", "ms")
    ):
        raise ValueError("Invalid study telemetry.")
    if not 1 <= report["requests"] <= BUDGET or sorted(r["request"] for r in attempts) != list(
        range(1, report["requests"] + 1)
    ):
        raise ValueError("Invalid request ledger.")
    # A duplicate reflection can reuse a rule that has already been read.
    introduced = {"baseline": 0, "manual": 0}
    previous = 0
    for i, proposal in enumerate(proposals, 1):
        arm = proposal["proposal"]
        if (
            proposal["request"] <= previous
            or arm == "baseline"
            or (arm not in introduced and arm != f"gepa-{i}")
        ):
            raise ValueError("Invalid proposal sequence.")
        previous = proposal["request"]
        introduced.setdefault(arm, previous)
    catalogue = {case["id"]: case for split in cases.values() for case in split}
    index = {}
    for row in rows:
        key = row["arm"], row["id"]
        if key in index or row["arm"] not in instructions or row["id"] not in catalogue:
            raise ValueError("Unexpected or repeated read.")
        if row["request"] <= introduced[row["arm"]]:
            raise ValueError("Read precedes its instruction proposal.")
        if row["prediction"] != "failed":
            out = judge(catalogue[row["id"]]["input"], {k: row[k] for k in ("quote", "reason")})
            if row["prediction"] != out["verdict"]:
                raise ValueError("Verdict does not match the recorded assessment.")
        index[key] = row

    def panel(arm, split):
        try:
            return [index[arm, case["id"]] for case in cases[split]]
        except KeyError as exc:
            raise ValueError("Missing required case.") from exc

    scores = {name: metrics(cases["development"], panel(name, "development")) for name in hashes}
    winner = nominate(scores)
    if winner != report["winner"] or scores != report["development"]:
        raise ValueError("Development selection changed.")
    holdout = cases["holdout"]
    hidden = {case["id"] for case in holdout}
    actual = sorted((r["request"], r["arm"], r["id"]) for r in rows if r["id"] in hidden)
    start = len(attempts) - 2 * len(holdout) + 1
    expected = [
        (n, arm, case["id"])
        for n, (arm, case) in enumerate(_holdout_schedule(holdout, winner), start)
    ]
    if actual != expected:
        raise ValueError("Holdout reads do not match the frozen comparison.")
    paired = {arm: panel(arm, "holdout") for arm in ("baseline", winner)}
    gate = decision(cases["holdout"], paired["baseline"], paired[winner], scores[winner])
    if gate != report["gate"]:
        raise ValueError("Release decision changed.")
    return {
        "study_id": digest(report),
        "candidate": winner,
        "digest": hashes[winner],
        "gate": gate,
        "requests": len(attempts),
        "tokens": sum(row["input_tokens"] + row["output_tokens"] for row in attempts),
    }


def replay_published(run, cases, binding, judge, *, study_id):
    """Only the published comparison may supply a historical recommendation."""
    # The report digest sorts object keys. Check presentation order separately.
    if set(run) != {"cases", "report"} or json.dumps(run["cases"]) != json.dumps(cases):
        raise ValueError("Recorded cases changed.")
    summary = replay(run["report"], cases, binding, judge)
    if summary["study_id"] != study_id:
        raise ValueError("Unexpected study ID.")
    return summary


def review(
    events,
    cases,
    binding,
    judge,
    *,
    published,
    action="status",
    study_id=None,
    reviewer=None,
    reason=None,
):
    """Only an operator command can append a decision to a completed local run."""
    if action not in ("status", "approve", "rollback"):
        raise ValueError("Unknown release action.")
    evaluated = [data for kind, data in events if kind == "evaluated"]
    if not evaluated:
        if action != "status":
            raise ValueError("No completed evaluation.")
        return {
            "state": "incomplete" if events else "unstarted",
            "reserved": sum(kind == "reserved" for kind, _ in events),
        }, None
    if len(evaluated) != 1:
        raise ValueError("Multiple evaluations for the same holdout.")
    report = evaluated[0]
    summary = replay(report, cases, binding, judge)
    expected = [
        (
            "started",
            {
                k: report[k]
                for k in ("binding", "started", "budget", "limits", "corpus", "protocol")
            },
        )
    ]
    attempts = sorted(report["rows"] + report["reflections"], key=lambda r: r["request"])
    for i, row in enumerate(attempts):
        if i == len(attempts) - 2 * len(cases["holdout"]):
            expected.append(
                (
                    "frozen",
                    {
                        k: report[k]
                        for k in ("winner", "instructions", "digests", "development", "gepa_choice")
                    },
                )
            )
        expected.append(("reserved", {k: row[k] for k in ("request", "id", "arm")}))
        expected.append(("proposed" if row["arm"] == "reflection" else "measured", row))
    expected.append(("evaluated", report))
    if events[: len(expected)] != expected:
        raise ValueError("Study does not match the original request journal.")
    history = events[len(expected) :]
    transitions = [kind for kind, _ in history]
    if transitions not in ([], ["approve"], ["approve", "rollback"]) or any(
        data["study_id"] != summary["study_id"]
        or data["digest"] != summary["digest"]
        or not data["reviewer"].strip()
        or not data["reason"].strip()
        for _, data in history
    ):
        raise ValueError("Invalid release history.")
    # A published panel is still useful for regression testing. A subsequent
    # successful replication cannot become a new release decision.
    held_out = {
        " ".join(c["input"][k].casefold().split())
        for c in cases["holdout"]
        for k in ("claim", "passage")
    }
    if (
        not transitions
        and not summary["gate"]["blockers"]
        and any(" ".join(t.casefold().split()) in held_out for t in published)
    ):
        summary["gate"] = {
            **summary["gate"],
            "status": "hold",
            "blockers": ["previously exposed holdout"],
        }
    if transitions and summary["gate"]["blockers"]:
        raise ValueError("Cannot activate a blocked study.")
    active = transitions == ["approve"]
    version = "1.1.0"
    summary.update(
        state="active" if active else "rolled back" if transitions else summary["gate"]["status"],
        candidate_version=version,
        active_version=version if active else binding["version"],
        history=history,
        instructions=report["instructions"][report["winner"]],
    )
    if action == "status":
        return summary, None
    if (
        study_id != summary["study_id"]
        or not reviewer
        or not reviewer.strip()
        or not reason
        or not reason.strip()
    ):
        raise ValueError("Supply the exact study ID, reviewer and decision reason.")
    if action == "approve" and (transitions or summary["gate"]["blockers"]):
        raise ValueError("Candidate is blocked or already reviewed.")
    if action == "rollback" and not active:
        raise ValueError("No active candidate to roll back.")
    return summary, {
        "study_id": study_id,
        "reviewer": reviewer.strip(),
        "reason": reason.strip(),
        "at": datetime.now(UTC).isoformat(),
        "digest": summary["digest"],
    }


def substitutions(reference, candidate, project: ReplayProfiles):
    """Freeze one-variable comparisons. The published panel is permanently diagnostic."""
    from .domain import SUBSTITUTION, substitution_axis, substitution_decision

    axis = None
    if candidate is not None:
        if any(reference[k] != candidate[k] for k in ("version", "corpus")):
            raise ValueError("Different comparison protocol or case panel.")
        axis = substitution_axis(reference["binding"], candidate["binding"])
    comparisons = []

    def contrast(change, route, prompt, old, new, source):
        comparisons.append(
            {
                "change": change,
                "route": route,
                "prompt": prompt,
                "source": source,
                **substitution_decision(old, new),
            }
        )

    def evaluate(report, source):
        runs = project(report)
        for route in ("full", "original", "scoped_change", "delegate_changes", "delegate_retained"):
            contrast(
                "remove_skill", route, "skill", runs[route, "skill"], runs[route, "minimal"], source
            )
        for prompt in ("minimal", "skill"):
            for route in ("scoped_change", "delegate_changes", "delegate_retained"):
                contrast(
                    route, "original", prompt, runs["original", prompt], runs[route, prompt], source
                )
        return runs

    control = evaluate(reference, "reference")
    if axis:
        replacement = evaluate(candidate, "candidate")
        # Both schedules have been verified. Only the minimal control can
        # carry over unchanged when the skill alone is replaced.
        paired = {"minimal", "skill"} if axis == "model" else {"skill"}
        changed = {
            old["arm"]
            for old, new in zip(reference["calls"], candidate["calls"], strict=True)
            if old != new
        }
        if not paired <= changed:
            raise ValueError("A relabelled control arm is not a challenger recording.")
        for (route, prompt), before in control.items():
            if prompt in paired:
                contrast(axis, route, prompt, before, replacement[route, prompt], "paired")

    plan = {
        "protocol": SUBSTITUTION,
        "corpus": reference["corpus"],
        "reference": reference["binding"],
        "reference_digest": digest(reference),
        "candidate": candidate["binding"] if axis else None,
        "candidate_digest": digest(candidate) if axis else None,
        "p95_limit_ms": LIMITS["p95_ms"],
        "min_saving": LIMITS["min_saving"],
    }
    return {
        **plan,
        "study_id": digest(plan),
        "axis": axis,
        "release": {
            "status": "hold",
            "reason": "Published examples require a fresh, independently labelled evaluation before release.",
        },
        "comparisons": comparisons,
    }


def repeated_comparison(rounds):
    """Review every round independently. Public replications never grant release."""
    from .domain import substitution_decision

    scores = []
    for profiles in rounds:
        control = profiles["original"]
        scores.append(
            {
                "metrics": {key: p["score"] for key, p in profiles.items()},
                "comparisons": {
                    key: substitution_decision(control, p)
                    for key, p in profiles.items()
                    if key != "original"
                },
            }
        )
    return {"scores": scores, "release": "hold"}

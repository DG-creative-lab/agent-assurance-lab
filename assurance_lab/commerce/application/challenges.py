"""One fresh context per passage and no automatic retries or release side effects."""

from datetime import UTC, datetime

from ..domain.challenges import CORPUS, SIZE, blind, fingerprint


def run(rows, binding, read, record):
    if len(rows) != SIZE or fingerprint(rows) != CORPUS:
        raise ValueError("Expected the complete diagnostic panel.")
    tasks = [({"request": i, "id": item["id"]}, item) for i, item in enumerate(blind(rows), 1)]
    return _execute("reader-challenges/v1", CORPUS, tasks, binding, read, record)


def run_repeats(rows, binding, read, record):
    from ..domain import repeatability as study

    return _execute(study.VERSION, study.CORPUS, study.schedule(rows), binding, read, record)


def _execute(version, corpus, tasks, binding, read, record):
    started = {
        "version": version,
        "binding": binding,
        "corpus": corpus,
        "started": datetime.now(UTC).isoformat(),
    }
    record("started", started)
    results = []
    for reservation, item in tasks:
        record("reserved", reservation)
        result, usage = read(item["input"].copy())
        outcome = {**reservation, **usage, "result": result}
        record("measured", outcome)
        results.append(outcome)
    report = {**started, "rows": results, "finished": datetime.now(UTC).isoformat()}
    record("evaluated", report)
    return report


def replay(rows, report, binding):
    """Verify every stored assessment against its own passage, then score whole families."""
    if (
        report["version"] != "reader-challenges/v1"
        or report["binding"] != binding
        or report["corpus"] != CORPUS
        or fingerprint(rows) != CORPUS
    ):
        raise ValueError("Different challenge set or reader revision.")
    outcomes = {}
    for i, (case, call) in enumerate(zip(rows, report["rows"], strict=True), 1):
        if call["id"] != case["id"] or call["request"] != i:
            raise ValueError("Unpaired challenge response.")
        answer = _assessment(case, call)
        verdict, quote = (answer["verdict"], answer["quote"]) if answer else ("failed", "")
        match = verdict == case["expected"]
        outcomes[case["id"]] = {
            "match": match,
            "prediction": verdict,
            "missing_anchors": [a for a in case["anchors"] if a not in quote] if match else [],
        }

    def counts(subset):
        scores = [outcomes[c["id"]] for c in subset]
        families = {c["family"] for c in subset}
        missed = {c["family"] for c in subset if not outcomes[c["id"]]["match"]}
        return {
            "cases": len(subset),
            "matches": sum(s["match"] for s in scores),
            "families": len(families),
            "complete": len(families - missed),
            "wrong_decisive": sum(
                not s["match"] and s["prediction"] in ("supports", "contradicts") for s in scores
            ),
            "missed_decisive": sum(
                not s["match"] and s["prediction"] == "insufficient" for s in scores
            ),
            "failures": sum(s["prediction"] == "failed" for s in scores),
            "quote_flags": sum(bool(s["missing_anchors"]) for s in scores),
        }

    return {
        "total": counts(rows),
        "by_kind": {
            k: counts([c for c in rows if c["kind"] == k])
            for k in ("merchant", "fictional", "control")
        },
        "outcomes": outcomes,
    }


def _assessment(case, call):
    from ..domain.validator import judge

    if any(
        type(call[k]) is not int or call[k] < 1 for k in ("ms", "input_tokens", "output_tokens")
    ):
        raise ValueError("Missing call measurement.")
    result = call["result"]
    if result["status"] == "assessed":
        answer = result["assessment"]
        if judge(case["input"], {k: answer[k] for k in ("quote", "reason")}) != answer:
            raise ValueError("Changed assessment.")
        return answer
    elif result["status"] == "failed" and "assessment" not in result:
        return None
    else:
        raise ValueError("Invalid response state.")


def replay_repeats(rows, report, binding):
    from math import ceil, comb

    from ..domain import repeatability as study

    if (report["version"], report["corpus"], report["binding"]) != (
        study.VERSION,
        study.CORPUS,
        binding,
    ):
        raise ValueError("Unexpected study or reader binding.")
    by_case = {row["id"]: [] for row in rows}
    calls = report["rows"]
    for (reservation, case), call in zip(study.schedule(rows), calls, strict=True):
        if any(call[k] != v for k, v in reservation.items()):
            raise ValueError("Unexpected case or round.")
        by_case[case["id"]].append(_assessment(case, call))
    results = {key: study.consistency(series) for key, series in by_case.items()}
    totals = {k: sum(r[k] for r in results.values()) for k in next(iter(results.values()))}
    return {
        "total": {
            **totals,
            "cases": len(rows),
            "planned_pairs": len(rows) * comb(study.ROUNDS, 2),
            "requests": len(calls),
            "tokens": sum(c["input_tokens"] + c["output_tokens"] for c in calls),
            "p95_ms": sorted(c["ms"] for c in calls)[ceil(0.95 * len(calls)) - 1],
        },
        "outcomes": results,
    }

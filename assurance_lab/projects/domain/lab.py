"""Project decisions and history are projections of the same immutable evidence."""

from . import key, now
from .observations import superseded


def current_cases(state):
    return {
        item["id"]: item["data"]["capture"]
        for item in state["artefacts"]
        if item["kind"] == "investigation" and not superseded(state, item["id"])
    }


def pending(state, eligible):
    active = current_cases(state)
    seen = set()
    acknowledged = {(row["event"], row["case"]) for row in state.get("source_reviews", [])}
    tasks = []
    for event in reversed(state.get("source_checks", [])):
        if event["outcome"] not in ("first", "changed"):
            continue
        for case in event["cases"]:
            slot = (case, event["series"])
            if case not in active or slot in seen:
                continue
            seen.add(slot)
            if event["file"] in eligible and (event["id"], case) not in acknowledged:
                tasks.append({"event": event["id"], "case": case})
    return tasks


def acknowledge(state, eligible, actor, event, case):
    if {"event": event, "case": case} not in pending(state, eligible):
        raise ValueError("This review is no longer pending.")
    state.setdefault("source_reviews", []).append(
        {"id": key(), "actor": actor, "recorded": now(), "event": event, "case": case}
    )


def history(state):
    """Preserve the distinction between a request, its result and a subsequent review."""
    events = []

    def emit(row, label, trigger, status, at, **extra):
        events.append(
            dict(
                label=label,
                trigger=trigger,
                status=status,
                at=at,
                actor=row.get("actor", row.get("collector")),
                case=row.get("artefact"),
                id=row.get("id"),
                **extra,
            )
        )

    for row in state.get("observations", []):
        label = "Observation corrected" if row["correction_of"] else "Observation saved"
        emit(
            row,
            label,
            "Probe result" if row.get("probe") else "User submission",
            row["status"],
            row["recorded"],
            detail=row["question"],
            origin=row["origin"],
            reason=row.get("reason"),
            correction_of=row["correction_of"],
        )
    for ledger, label in [
        ("collections", "Variant lookup"),
        ("probes", "Research probe"),
        ("citation_checks", "Citation check"),
        ("evidence_runs", "Evidence investigation"),
    ]:
        for row in state.get(ledger, []):
            emit(row, label, "User approval", "approved", row["approved"])
            if row["status"] != "pending":
                emit(
                    row,
                    label,
                    "Recorded result",
                    row["status"],
                    row.get("finished") or row.get("closed") or row["approved"],
                    detail=(row.get("decision") or {}).get("reason") or row.get("reason"),
                    usage=row.get("usage"),
                    elapsed_ms=row.get("elapsed_ms"),
                )
            if resolution := row.get("resolution"):
                emit(
                    {**resolution, "id": row["id"]},
                    "Probe reviewed",
                    "User review",
                    resolution["decision"],
                    resolution["recorded"],
                )
    for row in state.get("citation_reviews", []):
        emit(
            row,
            "Citation reviewed",
            "User review",
            row["verdict"],
            row["recorded"],
            detail=row["claim"],
        )
    for ledger, label in [
        ("validation_cases", "Validation saved"),
        ("validation_notes", "Feedback saved"),
    ]:
        for row in state.get(ledger, []):
            emit(row, label, "User request", "saved", row["created"], detail=row.get("reason"))
    for row in state.get("source_checks", []):
        emit(
            row,
            "Source checked",
            "Source upload",
            row["outcome"],
            row["recorded"],
            file=row["file"],
            cases=row["cases"],
            policy=row["policy"],
            revision=row["revision"],
            previous=row.get("previous"),
            usage={"requests": 0},
        )
    for row in state.get("source_reviews", []):
        emit(
            {**row, "artefact": row["case"]},
            "Source acknowledged",
            "User review",
            "acknowledged",
            row["recorded"],
            event=row["event"],
        )
    return sorted(events, key=lambda r: r["at"], reverse=True)

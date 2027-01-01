"""Project decisions and history are projections of the same immutable evidence."""

from . import key, now
from .observations import digest, superseded


def current_cases(state):
    return {
        item["id"]: item["data"]["capture"]
        for item in state["artefacts"]
        if item["kind"] == "investigation" and not superseded(state, item["id"])
    }


def bindings(state):
    """Bind append-only ledger positions to immutable answer and source revisions."""
    if not any(state.get(k) for k in ("citation_reviews", "citation_checks", "evidence_runs")):
        return []
    answers = {
        a["id"]: digest(a["data"]) for a in state["artefacts"] if a["kind"] == "investigation"
    }
    files = {f["id"]: digest(f["text"]) for f in state["files"]}
    result = []

    def add(ref, case, basis, source, claim, assessment, citation, *, unresolved=False):
        if (
            case in answers
            and answers[case] == basis
            and source["file"] in files
            and files[source["file"]] == source["file_revision"]
        ):
            result.append(
                {
                    "ref": ref,
                    "case": case,
                    "file": source["file"],
                    "citation": citation,
                    "claim": claim,
                    "quote": assessment["quote"],
                    "verdict": assessment["verdict"],
                    "unresolved": unresolved,
                }
            )

    for i, row in enumerate(state.get("citation_reviews", [])):
        add(
            ["citation_reviews", i],
            row["artefact"],
            row["basis"],
            row,
            row["claim"],
            row,
            row["citation"],
        )
    for i, row in enumerate(state.get("citation_checks", [])):
        if row["status"] == "assessed":
            plan = row["plan"]
            add(
                ["citation_checks", i],
                row["artefact"],
                plan["answer_revision"],
                plan,
                plan["claim"],
                row["assessment"],
                plan["citation"],
            )
    for i, row in enumerate(state.get("evidence_runs", [])):
        if row["status"] != "completed":
            continue
        plan = row["plan"]
        for j, step in enumerate(row["steps"]):
            source = plan["sources"][j]
            if source["cited"] and step["file"] == source["file"] and step["status"] == "assessed":
                add(
                    ["evidence_runs", i, j],
                    row["artefact"],
                    plan["answer_revision"],
                    source,
                    plan["claim"],
                    step["assessment"],
                    source["source"],
                    unresolved=row["decision"]["action"] != "supports",
                )
    return result


def inbox(state, eligible):
    # Follow only recorded duplicate links. An expired intermediate copy still
    # connects its renewal to the original event, but cannot itself be shown.
    origins, current = {}, {}
    for check in state.get("source_checks", []):
        file = check["file"]
        if check["outcome"] in ("first", "changed"):
            origins[file] = check["id"]
        elif check["outcome"] == "duplicate" and check["previous"] in origins:
            origins[file] = origins[check["previous"]]
        if file in origins and file in eligible:
            current[origins[file]] = file

    active = current_cases(state)
    seen = set()
    acknowledged = {(row["event"], row["case"]) for row in state.get("source_reviews", [])}
    tasks, watching = [], []
    for event in reversed(state.get("source_checks", [])):
        if event["outcome"] not in ("first", "changed"):
            continue
        for case in event["cases"]:
            slot = (case, event["series"])
            if case not in active or slot in seen:
                continue
            seen.add(slot)
            if event["id"] in current and (event["id"], case) not in acknowledged:
                impact = event.get("impacts", {}).get(case, {})
                queue = watching if impact.get("priority") == "watch" else tasks
                queue.append({"event": event["id"], "case": case})
    tasks.extend(watching)
    return {"pending": tasks, "source_files": {t["event"]: current[t["event"]] for t in tasks}}


def pending(state, eligible):
    return inbox(state, eligible)["pending"]


def acknowledge(state, eligible, actor, event, case):
    reviews = inbox(state, eligible)
    if {"event": event, "case": case} not in reviews["pending"]:
        raise ValueError("This review is no longer pending.")
    state.setdefault("source_reviews", []).append(
        {
            "id": key(),
            "actor": actor,
            "settings_revision": state["settings_revision"],
            "recorded": now(),
            "event": event,
            "case": case,
            "file": reviews["source_files"][event],
        }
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
            formation=state.get("formation_checks", {}).get(row["id"]),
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
            discovery_only=row.get("discovery_only", []),
            policy=row["policy"],
            revision=row["revision"],
            previous=row.get("previous"),
            claim_policy=row.get("claim_policy"),
            impacts=row.get("impacts", {}),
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
            file=row.get("file"),
        )
    for row in state.get("drafts", []):
        emit(
            {**row, "artefact": row["case"], "actor": "Tess"},
            "Knowledge draft",
            "Offline evidence review",
            row["route"],
            row["recorded"],
            detail=row["statement"],
            revision=row["revision"],
            policy=row["policy"],
            usage={"requests": 0},
        )
    for row in state.get("draft_reviews", []):
        emit(
            row,
            "Draft reviewed",
            "Analyst review",
            row["choice"],
            row["recorded"],
            detail=row["note"],
            revision=row["revision"],
            draft=row["draft"],
        )
    for group, label in (("beliefs", "Belief recorded"), ("patterns", "Pattern proposed")):
        for row in state.get(group, []):
            emit(
                {**row, "artefact": row.get("case")},
                label,
                "Analyst revision" if row["previous"] else "Analyst submission",
                row["initial"],
                row["recorded"],
                detail=row["statement"],
                revision=row["revision"],
                previous=row["previous"],
                policy=row["policy"],
            )
    return sorted(events, key=lambda r: r["at"], reverse=True)

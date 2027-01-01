"""Immutable drafts and separate human dispositions. Never part of searchable memory."""

from . import now, text
from .observations import digest

FIELDS = {"review-draft": {"draft", "choice", "note"}}


def _stamp(state, item):
    return digest([state["tenant"], state["id"], item])


def _append(state, collection, **fields):
    item = dict(
        **fields,
        settings_revision=state["settings_revision"],
        revision=state["revision"] + 1,
        recorded=now(),
    )
    identity = _stamp(state, item)
    state.setdefault(collection, []).append({**item, "id": identity})
    return identity


def _checked(state, collection):
    for row in state.get(collection, []):
        item = row.copy()
        if item.pop("id") != _stamp(state, item):
            raise ValueError("Knowledge draft revision mismatch.")
        yield row


def _reports(state):
    return {a["id"]: a["data"] for a in state["artefacts"] if a["kind"] == "investigation"}


def project(state, knowledge):
    reviews = {r["draft"]: r for r in _checked(state, "draft_reviews")}
    decisions = {b["draft"]: b["id"] for b in knowledge["beliefs"].values() if b.get("draft")}
    rows = {}
    reports = _reports(state)
    files = {f["id"]: f["text"] for f in state["files"]}
    for row in _checked(state, "drafts"):
        review = reviews.get(row["id"])
        status = review["choice"] if review else "pending"
        for case, stamp in row["evidence"].items():
            if case not in reports or digest(reports[case]) != stamp:
                raise ValueError("Draft evidence changed.")
            if case not in knowledge["missions"] and case != row.get("replaces"):
                status = "withdrawn"
        if row.get("belief"):
            belief = knowledge["beliefs"][row["belief"]]
            if digest(files.get(row["trigger"])) != row["source_digest"]:
                raise ValueError("Draft source changed.")
            source = knowledge["offers"].get(row["trigger"], {})
            replacements = [
                issue["replacement"]
                for issue in belief["issues"]
                if issue.get("file") == row["source"] and issue.get("replacement")
            ]
            if (
                belief["successor"]
                or row["case"] not in knowledge["missions"]
                or source.get("status") not in ("current", "duplicate")
                or source.get("replacement", row["trigger"]) not in replacements
            ):
                status = "withdrawn"
        rows[row["id"]] = {
            **row,
            "status": status,
            "review": review,
            "decision": decisions.get(row["id"]),
        }
    return rows


def collect(state, event, review):
    """Only current, permissioned project observations enter the offline policy."""
    reports = _reports(state)
    history = state["observations"]
    replaced = {e["correction_of"] for e in history}
    eligible = {
        e["id"]: e["artefact"]
        for e in history
        if e["status"] == "observed" and e["permission"] in ("public", "authorised")
    }
    current = eligible.get(event["id"])
    previous = eligible.get(event["correction_of"])
    # Only previously flagged observations may corroborate. A skipped duplicate
    # must not become a new witness when its original is corrected.
    incidents = {
        row["case"]: row for row in _checked(state, "drafts") if row["route"] in ("pattern", "case")
    }
    earlier = {
        case: reports[case]
        for key, case in eligible.items()
        if key not in replaced and case in incidents
    }
    for case, data in earlier.items():
        if digest(data) != incidents[case]["evidence"][case]:
            raise ValueError("Draft evidence changed.")
    checks = state.setdefault("formation_checks", {})
    if current:
        proposal = review(reports[current], earlier, reports.get(previous))
        checks[event["id"]] = {key: proposal[key] for key in ("policy", "route", "reason")}
        _propose(state, event, proposal, current, earlier, previous, reports)
    else:
        checks[event["id"]] = {
            "route": "skip",
            "reason": "No observed answer." if not event["artefact"] else "Permission is unknown.",
        }
    # A correction retires every dependent pattern. Preserve each surviving
    # incident in its own right, even if the replacement cannot be inspected.
    if previous:
        for case in earlier:
            if previous in incidents[case]["evidence"]:
                proposal = review(reports[case], {}, None)
                _propose(state, event, proposal, case, {}, None, reports)


def _propose(state, event, proposal, current, earlier, previous, reports):
    if proposal["route"] == "skip":
        return
    proposal = proposal.copy()
    partner = proposal.pop("partner")
    cases = [current]
    route = proposal["route"]
    if route == "pattern" and partner in earlier:
        cases.append(partner)
    elif route == "challenge" and previous and partner is None:
        cases.append(previous)
    elif route != "case" or partner is not None:
        raise ValueError("Unsupported draft evidence.")
    _append(
        state,
        "drafts",
        **proposal,
        trigger=event["id"],
        case=current,
        replaces=previous if route == "challenge" else None,
        evidence={case: digest(reports[case]) for case in cases},
    )


def source_changed(state, knowledge, incoming):
    """Use existing dependency edges. A replacement warrants inspection, not a verdict."""
    replacement = knowledge["offers"].get(incoming)
    if not replacement or replacement["status"] != "current":
        return
    stamp = digest(next(f["text"] for f in state["files"] if f["id"] == incoming))
    for belief in knowledge["beliefs"].values():
        if belief["successor"] or belief["case"] not in knowledge["missions"]:
            continue
        if any(
            d.get("belief") == belief["id"]
            and d["status"] != "withdrawn"
            and d["source_digest"] == stamp
            for d in knowledge["drafts"].values()
        ):
            continue
        for issue in belief["issues"]:
            if issue.get("replacement") != incoming:
                continue
            facts = [fact for fact in belief["facts"] if fact["file"] == issue["file"]]
            if all(
                fact["variant_id"] == replacement["variant_id"]
                and fact["quote"] in replacement["body"]
                for fact in facts
            ):
                continue
            _append(
                state,
                "drafts",
                trigger=incoming,
                case=belief["case"],
                belief=belief["id"],
                policy="belief-dependency/v1",
                route="challenge",
                source=issue["file"],
                source_digest=stamp,
                evidence={},
                statement="A saved offer changed. Recheck the belief from revision "
                + str(belief["revision"])
                + ".",
                reason="A quoted passage or the variant changed. The affected decision was “"
                + belief["decision"]
                + "”",
                challenge="Compare the old passage with the replacement for the same seller, variant and date.",
            )
            break


def resolve(state, projection, actor, data):
    identity = text(data["draft"])
    draft = projection["drafts"].get(identity)
    if not draft or draft["status"] != "pending" or data["choice"] not in ("kept", "dismissed"):
        raise ValueError("Choose a pending project draft and a review decision.")
    return _append(
        state,
        "draft_reviews",
        draft=identity,
        actor=actor,
        choice=data["choice"],
        note=text(data["note"], 700).strip(),
    )

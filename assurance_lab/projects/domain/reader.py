"""Read-time comparisons against earlier opinions. An opinion is not ground truth."""

from .observations import digest, superseded


def comparisons(state):
    rows = state.get("citation_checks", [])
    if not rows:
        return {}
    items = {a["id"]: a for a in state["artefacts"]}
    files = {f["id"]: f for f in state["files"]}
    first = {}
    for row in rows:
        first.setdefault(row["basis"], row["approved"])
    exposed = {}
    for run in state.get("evidence_runs", []):
        key = run["artefact"], run["plan"]["answer_revision"], run["plan"]["claim"]
        exposed.setdefault(key, run["approved"])
    seen = set()
    output = {}
    for row in rows:
        plan = row["plan"]
        aid = row["artefact"]
        source = files.get(plan["file"])
        info = state["quality"].get(aid)
        match = (aid, plan["file"], plan["citation"], plan["claim"])
        # Older receipts have no tool or skill revision. Never assign them today's version.
        key = (
            row["basis"],
            plan["policy"],
            plan["model"],
            plan.get("tool"),
            plan.get("skill"),
            plan.get("skill_sha256"),
        )
        if row["status"] != "assessed":
            output[row["id"]] = row["status"]
            continue
        if (
            not source
            or not info
            or superseded(state, aid)
            or digest(items[aid]["data"]) != plan["answer_revision"]
            or digest(source["text"]) != plan["file_revision"]
            or not any(plan["file"] in ref["files"] for ref in info["sources"])
        ):
            output[row["id"]] = "historical"
            continue
        basis = digest(items[aid]["data"])
        reviews = [
            r
            for r in state.get("citation_reviews", [])
            if (r["artefact"], r["file"], r["citation"], r["claim"]) == match
            and r["basis"] == basis
            and r["file_revision"] == plan["file_revision"]
        ]
        # A review after either reader was visible is ineligible even on a subsequent run.
        cutoff = first[row["basis"]]
        cutoff = min(cutoff, exposed.get((aid, basis, plan["claim"]), cutoff))
        votes = {r["verdict"] for r in reviews if r["recorded"] < cutoff}
        if key in seen:
            status = "repeat"
        elif not votes:
            status = "later_review" if reviews else "unreviewed"
        elif len(votes) > 1:
            status = "conflict"
        else:
            status = "agrees" if row["assessment"]["verdict"] in votes else "disagrees"
        output[row["id"]] = status
        seen.add(key)
    return output

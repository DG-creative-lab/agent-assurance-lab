"""Append-only project judgements. Current eligibility never rewrites a decision."""

from . import key, now, text
from .observations import digest

FIELDS = {
    "save-belief": {"case", "statement", "challenge", "decision", "evidence", "previous"},
    "propose-pattern": {"statement", "challenge", "beliefs", "previous"},
}
POLICY = "project-knowledge/v1"


def _fact(projection, mission, reference):
    if not isinstance(reference, dict) or set(reference) != {"file", "quote", "role"}:
        raise ValueError("Choose a source, an exact quote and its role.")
    source = projection["offers"].get(text(reference["file"]))
    if not source or source["status"] != "current" or source["market"] != mission["market"]:
        raise ValueError("Choose a current offer in the same market.")
    role = reference["role"]
    quote = text(reference["quote"], 1500).strip()
    if role not in ("support", "counter") or quote not in source["body"]:
        raise ValueError("Use an exact passage and identify how it bears on the belief.")
    return {
        **{k: v for k, v in source.items() if k != "body"},
        "quote": quote,
        "role": role,
        "same_day": mission["captured"] == source["captured"],
        "cited": source["page_id"] in mission["cited_pages"],
    }


def _belief(projection, data):
    case = text(data["case"])
    mission = projection["missions"].get(case)
    if not mission:
        raise ValueError("Select a current investigation.")
    evidence = data["evidence"]
    if not isinstance(evidence, list) or not 1 <= len(evidence) <= 8:
        raise ValueError("Select one to eight records.")
    facts = [_fact(projection, mission, ref) for ref in evidence]
    if len({f["variant_id"] for f in facts}) != 1:
        raise ValueError("Keep different product variants in separate beliefs.")
    if len({(f["file"], f["quote"]) for f in facts}) != len(facts):
        raise ValueError("Do not count the same excerpt twice.")
    if not any(f["role"] == "support" for f in facts):
        raise ValueError("Include at least one supporting passage.")
    return {
        "case": case,
        "mission": mission,
        "facts": facts,
        "decision": text(data["decision"], 700).strip(),
        "initial": "disputed" if any(f["role"] == "counter" for f in facts) else "recorded",
    }


def _pattern(projection, data):
    links = data["beliefs"]
    if not isinstance(links, list) or not 2 <= len(links) <= 12:
        raise ValueError("Select two to twelve case beliefs.")
    refs = []
    cases = set()
    pages = set()
    shared = set()
    for identity in links:
        item = projection["beliefs"].get(text(identity))
        if not item or item["status"] != "recorded" or item["case"] in cases:
            raise ValueError("Select current uncontested beliefs from distinct cases.")
        cases.add(item["case"])
        supporting = {fact["page_id"] for fact in item["facts"] if fact["role"] == "support"}
        shared.update(pages & supporting)
        pages.update(supporting)
        refs.append({"id": identity, "revision": item["stamp"]})
    return {"beliefs": refs, "initial": "proposed", "pages": len(pages), "shared": len(shared)}


def append(state, projection, actor, action, data):
    group = "beliefs" if action == "save-belief" else "patterns"
    entry = _belief(projection, data) if group == "beliefs" else _pattern(projection, data)
    if "draft" in data:
        draft = projection["drafts"].get(text(data["draft"]))
        if (
            not draft
            or draft["status"] != "kept"
            or draft["route"] == "pattern"
            or draft["decision"]
            or draft["case"] != entry.get("case")
            or draft.get("belief") != data["previous"]
        ):
            raise ValueError("Choose a kept draft for this decision.")
        entry["draft"] = draft["id"]
    previous = data["previous"]
    if previous is not None:
        earlier = projection[group].get(text(previous))
        if not earlier or earlier.get("successor") or earlier.get("case") != entry.get("case"):
            raise ValueError("Revise the latest entry in the same case.")
    item = {
        **entry,
        "id": key(),
        "previous": previous,
        "actor": actor,
        "settings_revision": state["settings_revision"],
        "recorded": now(),
        "statement": text(data["statement"], 1000).strip(),
        "challenge": text(data["challenge"], 700).strip(),
        "revision": state["revision"] + 1,
        "as_of": projection["as_of"],
        "policy": POLICY,
    }
    state.setdefault(group, []).append(
        {**item, "stamp": digest([state["tenant"], state["id"], item])}
    )
    return item["id"]


def _view(state, group):
    revisions = state.get(group, [])
    successors = {r["previous"]: r["id"] for r in revisions if r["previous"]}
    result = {}
    for row in revisions:
        item = row.copy()
        stamp = item.pop("stamp")
        if stamp != digest([state["tenant"], state["id"], item]):
            raise ValueError("Project knowledge revision mismatch.")
        result[row["id"]] = {**row, "successor": successors.get(row["id"])}
    return result


def project(state, index):
    beliefs = _view(state, "beliefs")
    patterns = _view(state, "patterns")
    for item in beliefs.values():
        issues = []
        mission = index["missions"].get(item["case"])
        if not mission or item["mission"]["response"] != mission["response"]:
            issues.append({"reason": "answer_changed"})
        remaining = []
        for fact in item["facts"]:
            source = index["offers"].get(fact["file"])
            if not source or fact["revision"] != source["revision"]:
                issues.append({"file": fact["file"], "reason": "unavailable"})
            elif source["status"] not in ("current", "duplicate"):
                issues.append(
                    {
                        "file": fact["file"],
                        "reason": source["status"],
                        "replacement": source.get("replacement"),
                    }
                )
            elif fact["role"] == "support":
                remaining.append(fact["offer"])
        status = item["initial"]
        if item["successor"]:
            status = "superseded"
        elif any(change["reason"] != "expired" for change in issues):
            status = "needs_review"
        elif issues:
            status = "narrowed" if remaining else "expired"
            if remaining and item["initial"] == "disputed":
                status = "needs_review"
        item.update(status=status, issues=issues, remaining=remaining)
    for item in patterns.values():
        issues = []
        for ref in item["beliefs"]:
            target = beliefs.get(ref["id"])
            if not target or ref["revision"] != target["stamp"]:
                raise ValueError("Missing pattern evidence.")
            if target["status"] != "recorded":
                issues.append({"belief": ref["id"], "reason": target["status"]})
        status = "needs_review" if issues else "proposed"
        item.update(status="superseded" if item["successor"] else status, issues=issues)
    return {**index, "beliefs": beliefs, "patterns": patterns}

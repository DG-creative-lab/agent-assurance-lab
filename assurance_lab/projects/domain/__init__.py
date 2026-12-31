"""Project context is reusable. Messages and files are always untrusted input."""

import hashlib
import json
from datetime import UTC, date, datetime
from uuid import uuid4

LABELS = {"product", "market", "audience", "need", "restriction", "source", "sku", "review_by"}
EXTENSIONS = {"txt", "md", "csv", "json"}


def now():
    return datetime.now(UTC).isoformat()


def key():
    return uuid4().hex


def text(value, limit=120, *, blank=False):
    if (
        not isinstance(value, str)
        or len(value) > limit
        or "\x00" in value
        or (not blank and not value.strip())
    ):
        raise ValueError(f"Enter text up to {limit:,} characters")
    return value


def title(value):
    name = text(value).strip()
    if not name.isprintable():
        raise ValueError("Use a single line for the name")
    return name


def knowledge(name, content):
    name = title(name)
    suffix = name.rsplit(".", 1)[-1].lower()
    if "/" in name or "\\" in name or "." not in name or suffix not in EXTENSIONS:
        raise ValueError("Choose a TXT, MD, CSV or JSON file")
    text(content, 250_000)
    if len(content.encode()) > 250_000:
        raise ValueError("Choose a UTF-8 file smaller than 250 KB")
    if suffix == "json":
        json.loads(content)
    # Match universal-newline reads before source comparisons and revision digests.
    content = content.replace("\r\n", "\n").replace("\r", "\n")
    return {"id": key(), "name": name, "text": content, "created": now()}


def find(items, identity):
    for item in items:
        if item["id"] == identity:
            return item
    raise PermissionError("Item is unavailable in this project")


def labels(value):
    pairs = {}
    for line in value.splitlines():
        k, sep, v = line.partition(":")
        if sep:
            pairs[k.strip().lower()] = v.strip()
    if value.lstrip().startswith("{"):
        try:
            raw = json.loads(value)
            if isinstance(raw, dict):
                pairs = {k.strip().lower(): v for k, v in raw.items() if isinstance(v, str)}
        except ValueError:
            pass
    return {k: v for k, v in pairs.items() if k in LABELS and v and len(v) <= 4000}


def sources(state):
    """Only explicitly reusable knowledge and plan fields are searchable."""
    for doc in state["files"]:
        yield "file", doc, doc["text"], labels(doc["text"])
    seen = set()
    for plan in reversed(state["artefacts"]):
        if plan["kind"] == "plan":
            values = {k: v for k, v in plan["data"]["inputs"].items() if k in LABELS and v}
            signature = tuple(sorted(values.items()))
            if not values or signature in seen:
                continue
            seen.add(signature)
            body = "\n".join(f"{k}: {v}" for k, v in values.items())
            yield "plan", plan, body, values


def expired(values):
    deadline = values.get("review_by")
    try:
        return bool(deadline) and date.fromisoformat(deadline) < date.today()
    except ValueError:
        return True


def review_key(state, query, decision, hit, body):
    """A project opinion about this precise passage. Never a grant or a verified fact."""
    dependency = [
        "source-review-v1",
        state["tenant"],
        state["id"],
        state["instructions"],
        query,
        decision["method"],
        decision["policy"],
        hit["id"],
        hit["kind"],
        hit["name"],
        hit["created"],
        body,
        hit["start"],
        hit["excerpt"],
    ]
    return hashlib.sha256(json.dumps(dependency, ensure_ascii=False).encode()).hexdigest()


def review_rank(item):
    priority = {"useful": 0, "insufficient": 2}.get((item.get("review") or {}).get("value"), 1)
    return priority, item["rank"]


def prepare_turn(state, chat, message, source, entry, method, limit):
    """Build bounded working memory from structured fields. No transcript replay."""
    previous = chat.get("plan")
    fields = {}
    origins = {}

    def apply(values, origin):
        if "restriction" in values and "source" not in values:
            # An unrelated source must never lend authority to a new restriction.
            fields["source"] = ""
            origins.pop("source", None)
        fields.update(values)
        origins.update({k: origin for k in values if k in LABELS and values[k]})

    if previous:
        fields.update(previous["inputs"])
        origins.update(chat.get("context", {}).get("origins", {}))
        for k in LABELS:
            if fields.get(k):
                origins.setdefault(k, "Saved plan")
    else:
        apply(labels(state["instructions"]), "Project settings")
        if chat.get("basis") is not None:
            basis = find(state["artefacts"], chat["basis"])
            if basis["kind"] != "plan":
                raise ValueError("Only a saved plan can supply assumptions")
            inputs = basis["data"]["inputs"]
            if expired(inputs):
                raise ValueError("Review this plan’s date before using it in a new chat.")
            apply({k: inputs[k] for k in LABELS if inputs.get(k)}, "Selected plan")
        if source:
            doc = find(state["files"], source)
            values = labels(doc["text"])
            if expired(values):
                raise ValueError(
                    "The file’s review date has passed or is invalid. Choose a current source."
                )
            apply(values, doc["name"])
        fields.update(request=message, entry=entry, method=method, involvement="guided")
    explicit = labels(message)
    if explicit:
        apply(explicit, "Chat")
    elif previous:
        missing = ["product", "market"] + (["need"] if fields["entry"] == "brief" else [])
        if fields["restriction"] and not fields["source"]:
            missing.append("source")
        field = next((k for k in missing if not fields[k]), None)
        if field:
            apply({field: message}, "Chat")
        elif previous["ready"]:
            apply({"need" if fields["entry"] == "brief" else "request": message}, "Chat")

    size = sum(len(v) for v in fields.values())
    if size > limit:
        raise ValueError(
            f"Planning context exceeds {limit:,} characters. Shorten the source or request. No fields were dropped."
        )
    return fields, {
        "origins": origins,
        "characters": size,
        "limit": limit,
        "prior_messages": len(chat["messages"]),
        "revision": state["revision"],
    }


def response(plan):
    if plan["questions"]:
        question = plan["questions"][0]
        if question.startswith("The review date"):
            return (
                question + " Update Source and Review_by (YYYY-MM-DD) together after verification."
            )
        return question
    inputs = plan["inputs"]
    return "\n\n".join(
        [
            f"I drafted a plan for {inputs['product']} using {plan['method']}. Market: {inputs['market']}.",
            "Start with this shopper question\n" + plan["scenarios"][0]["text"],
            plan["steps"][1],
            "Review the plan or record an observed answer. No external checks have run.",
        ]
    )


def new_chat(name):
    return {"id": key(), "name": name, "updated": now(), "messages": [], "file": None, "plan": None}


def artifact(chat, kind, name, data):
    return {
        "id": key(),
        "chat": chat["id"],
        "kind": kind,
        "name": name,
        "created": now(),
        "data": data,
    }

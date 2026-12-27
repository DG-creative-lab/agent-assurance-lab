"""Project actions. The server generates all role labels, artefact bodies and references."""

import json

from assurance_lab.contracts import Project

from .domain import (
    artifact,
    expired,
    find,
    knowledge,
    labels,
    new_chat,
    now,
    observations,
    prepare_turn,
    response,
    review_key,
    review_rank,
    sources,
    text,
    title,
)
from .domain import validation_memory as memory
from .ports import (
    Authorize,
    CheckClaim,
    Decide,
    FileSource,
    ProjectStore,
    RunMethod,
    Search,
    ValidationStore,
)


def create(store: ProjectStore, project: Project, name: str, instructions: str):
    state = {
        "tenant": project.tenant_id,
        "id": project.project_id,
        "name": title(name),
        "revision": 1,
        "updated": now(),
        "instructions": text(instructions, 4000, blank=True),
        "files": [],
        "chats": [],
        "artefacts": [],
    }
    store.commit(project, state, 0)
    return state


ACTIONS = {
    "settings": ("prepare", {"name", "instructions"}),
    "upload": ("import", {"name", "text"}),
    "rename": ("prepare", {"chat", "name"}),
    "message": ("prepare", {"chat", "text", "file", "basis", "entry", "method"}),
    "investigate": ("prepare", {"chat", "text", "file", "basis", "entry", "method"}),
    "save-plan": ("prepare", {"chat", "inputs", "queries", "catalogue", "variant"}),
    "observe": ("import", {"chat", "parent", "observation"}),
}


def check_claim(project: Project, store: FileSource, payload, check: CheckClaim):
    if (
        not isinstance(payload, dict)
        or set(payload) != {"revision", "claim"}
        or not isinstance(payload["claim"], dict)
    ):
        raise ValueError("Expected one claim and a project revision.")
    revision, count, files = store.file_snapshot(project)
    if type(payload["revision"]) is not int or payload["revision"] != revision:
        raise ValueError("This project has changed. Reload to review its latest sources.")
    result = check(payload["claim"], count, files)
    if result.get("missing") not in {"product", "market"} and result["checked"] == count:
        signature = memory.stamp(project, payload["claim"], result)
        hint = memory.compact(*store.validation_history(project)).get(signature)
        result.update(stamp=signature, prior=hint)
    if store.file_snapshot(project)[0] != revision:
        raise ValueError("Sources changed during validation. Reload before checking again.")
    return result


MEMORY_FIELDS = {
    "remember-check": {"revision", "claim", "stamp", "prediction", "observation"},
    "validation-feedback": {"revision", "case", "expected", "reason", "retest", "outcome"},
    "validation-memory": {"revision"},
}


def validation_action(
    project: Project, store: ValidationStore, authorize, check: CheckClaim, choices, action, payload
):
    if not isinstance(payload, dict) or set(payload) != MEMORY_FIELDS[action]:
        raise ValueError("Unexpected validation fields.")
    actor = authorize()
    state = store.read(project)
    revision = payload["revision"]
    if type(revision) is not int or revision != state["revision"]:
        raise ValueError("This project changed. Reload before continuing.")
    if action == "validation-memory":
        data = memory.replay(project, state, check)
        if store.file_snapshot(project)[0] != revision:
            raise ValueError("Sources changed during replay. Reload the project.")
        if actor != authorize():
            raise PermissionError
        return data
    if action == "remember-check":
        claim = payload["claim"]
        if not isinstance(claim, dict):
            raise ValueError("Supply a claim.")
        result = check(claim, len(state["files"]), state["files"])
        if result.get("missing") in {"product", "market"} or result["checked"] != len(
            state["files"]
        ):
            raise ValueError("Only scoped, complete checks can be saved.")
        case = memory.remember(state, actor, payload, result, memory.stamp(project, claim, result))
    else:
        saved = find(state.get("validation_cases", []), payload["case"])
        case = memory.annotate(state, actor, payload, choices(saved["claim"]))
    if actor != authorize():
        raise PermissionError
    _commit(project, store, state, revision)
    return {"state": state, "case": case}


def preview(state, payload, decide: Decide, search: Search):
    if not isinstance(payload, dict) or set(payload) != {"text", "revision", "method"}:
        raise ValueError("Expected a question and a method")
    if type(payload["revision"]) is not int or payload["revision"] != state["revision"]:
        raise ValueError("This project has changed. Reload to review its latest sources.")
    query = text(payload["text"], 4000).strip()
    decision = decide(query, payload["method"])
    defaults = labels(state["instructions"])
    docs = []
    metadata = {}
    excluded = 0
    for kind, item, body, values in sources(state):
        if expired(values):
            excluded += 1
            continue
        docs.append((item["id"], item["name"], body, kind, item["created"]))
        metadata[item["id"]] = {
            "fields": sorted(values),
            "conflicts": sorted(k for k, v in values.items() if k in defaults and defaults[k] != v),
        }
    results = search(docs, query)
    bodies = {doc[0]: doc[2] for doc in docs}
    for rank, row in enumerate(results, 1):
        row["rank"] = rank
        key = review_key(state, query, decision, row, bodies[row["id"]])
        row["review_key"] = key
        row["review"] = state.get("reviews", {}).get(key)
    results.sort(key=review_rank)
    return {
        "route": decision,
        "excluded": excluded,
        "matches": [{**row, **metadata[row["id"]]} for row in results],
    }


def review_match(project, store, authorize, payload, decide, search):
    """Recheck the eligible top three before saving a project-local judgement."""
    if not isinstance(payload, dict) or set(payload) != {
        "text",
        "revision",
        "method",
        "review_key",
        "value",
    }:
        raise ValueError("Expected a current source review")
    query = {k: payload[k] for k in ("text", "revision", "method")}
    state = store.read(project)
    result = preview(state, query, decide, search)
    key, value = payload["review_key"], payload["value"]
    if value not in ("useful", "insufficient", None):
        raise ValueError("Unknown review")
    item = next((row for row in result["matches"] if row["review_key"] == key), None)
    if item is None:
        raise ValueError("Search again to review this source.")
    reviews = state.setdefault("reviews", {})
    if value is None:
        reviews.pop(key, None)
    else:
        reviews[key] = {"value": value, "at": now()}
    item["review"] = reviews.get(key)
    # Restore the original search order on ties, including when clearing a review.
    result["matches"].sort(key=review_rank)
    authorize()
    _commit(project, store, state, query["revision"])
    return {"state": state, "preview": result}


def _commit(project, store, state, revision):
    state.update(updated=now(), revision=revision + 1)
    if len(json.dumps(state, ensure_ascii=False).encode()) > 16_000_000:
        raise ValueError("This local project has reached its 16 MB limit")
    store.commit(project, state, revision)


def change(
    project: Project,
    store: ProjectStore,
    authorize: Authorize,
    run: RunMethod,
    decide: Decide,
    action: str,
    payload: dict,
):
    permission, keys = ACTIONS[action]
    actor = authorize(permission)
    if not isinstance(payload, dict) or set(payload) != keys | {"revision"}:
        raise ValueError("Unexpected project fields")
    state = store.read(project)
    revision = payload["revision"]
    if type(revision) is not int or revision != state["revision"]:
        raise ValueError("This project has changed. Reload to see the latest version.")
    if action == "observe":
        return acquire(project, store, authorize, actor, run, state, payload)
    chats = state["chats"]
    chat = None
    saved = None
    if action == "settings":
        state.update(
            name=title(payload["name"]),
            instructions=text(payload["instructions"], 4000, blank=True),
        )
    elif action == "upload":
        state["files"].append(knowledge(payload["name"], payload["text"]))
    else:
        if payload["chat"] is None and action != "rename":
            chat = new_chat("")
        else:
            chat = find(chats, payload["chat"])
            chats.remove(chat)
        if action == "rename":
            chat["name"] = title(payload["name"])
        elif action in {"message", "investigate"}:
            message = text(payload["text"], 4000).strip()
            source = payload["file"]
            if source is not None:
                find(state["files"], source)
            basis = payload["basis"]
            if chat["messages"] and (source != chat["file"] or basis != chat.get("basis")):
                raise ValueError("Start a new chat to change the attached context")
            chat.update(file=source, basis=basis)
            previous = chat.get("plan")
            decision = decide(
                message, previous["inputs"]["method"] if previous else payload["method"]
            )
            if previous:
                decision["reason"] = "Continuing the method in this chat."
            fields, context = prepare_turn(
                state,
                chat,
                message,
                source,
                payload["entry"],
                decision["method"],
                decision["limit"],
            )
            chat["context"] = {**context, "route": decision}
            plan = run("plan", {"fields": fields})
            proposal = None
            if action == "investigate":
                authorize("prepare")
                proposal = run("investigator", plan)
                chat["context"]["agent"] = proposal["model"]
            chat["engine"] = "agent" if proposal else "rules"
            chat["plan"] = plan
            chat["name"] = chat["name"] or message.splitlines()[0][:72]
            chat["messages"].append({"role": "user", "text": message, "created": now()})
            if plan["ready"]:
                saved = artifact(
                    chat, "plan", plan["inputs"]["product"] + " · " + plan["method"], plan
                )
            chat["messages"].append(
                {
                    "role": "assistant",
                    "text": response(plan),
                    "proposal": proposal,
                    "created": now(),
                    "artefact": saved["id"] if saved else None,
                }
            )
        elif action == "save-plan":
            plan = run(
                "plan",
                {
                    "fields": payload["inputs"],
                    "catalogue": payload["catalogue"],
                    "variant": payload["variant"],
                },
            )
            queries = payload["queries"]
            if not isinstance(queries, list) or len(queries) != len(plan["scenarios"]):
                raise ValueError("Review the current plan before saving")
            for scenario, query in zip(plan["scenarios"], queries, strict=True):
                scenario["text"] = text(query, 4000)
            chat.pop("context", None)
            chat["plan"] = plan
            name = (plan["inputs"]["product"] or "Draft") + " · " + plan["method"]
            saved = artifact(chat, "plan", name, plan)
        if saved:
            _attach(state, chat, saved, activity=action == "save-plan")
        chat["updated"] = now()
        chats.insert(0, chat)
    authorize(permission)
    _commit(project, store, state, revision)
    return {
        "state": state,
        "chat": chat["id"] if chat else None,
        "artefact": saved["id"] if saved else None,
    }


def _attach(state, chat, saved, *, activity):
    state["artefacts"].append(saved)
    chat["name"] = chat["name"] or saved["name"][:72]
    if activity:
        chat["messages"].append(
            {
                "role": "activity",
                "text": "Saved " + saved["name"],
                "created": now(),
                "artefact": saved["id"],
            }
        )


def acquire(project, store, authorize, actor, run, state, payload):
    """Commit the collection event and optional brief in one manifest revision."""
    chat_id, parent = payload["chat"], payload["parent"]
    chats = state["chats"]
    chat = find(chats, chat_id) if chat_id is not None else None
    if parent is not None and not (parent == "published" and project.project_id == "Commerce"):
        original = memory.observation(state, parent)
        if original["chat"] != chat_id:
            raise PermissionError("Unrelated observation")
    if not isinstance(payload["observation"], dict):
        raise TypeError("Expected an observation.")
    fields = payload["observation"].copy()
    meta = fields.pop("acquisition", {})
    if not isinstance(meta, dict):
        raise TypeError("Expected acquisition fields.")
    if meta.get("status", "observed") == "observed":
        report = run("review", fields)
        capture = report["capture"]
    else:
        report = None
        capture = observations.missing(fields)
    event, duplicate = observations.prepare(
        state, actor, meta, fields["kind"], capture, report, parent
    )
    if duplicate:
        if event["artefact"]:
            chat_id = find(state["artefacts"], event["artefact"])["chat"]
    else:
        if report:
            if chat:
                chats.remove(chat)
            else:
                chat = new_chat("")
            chat_id = chat["id"]
            saved = artifact(chat, "investigation", report["comparison"]["target"], report)
            saved["parent"] = parent
            event["artefact"] = saved["id"]
            report["acquisition"] = event
            _attach(state, chat, saved, activity=True)
            chat["updated"] = now()
            chats.insert(0, chat)
        state.setdefault("observations", []).append(event)
    if authorize("import") != actor:
        raise PermissionError("Project access changed during collection.")
    if not duplicate:
        _commit(project, store, state, payload["revision"])
    return {
        "state": state,
        "chat": chat_id,
        "artefact": event["artefact"],
        "attempt": event["id"],
        "duplicate": duplicate,
    }

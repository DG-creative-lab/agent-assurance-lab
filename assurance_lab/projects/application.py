"""Project actions. The server generates all role labels, artefact bodies and references."""

import json
from copy import deepcopy
from dataclasses import dataclass
from threading import RLock
from time import monotonic

from assurance_lab.contracts import Project

from .domain import (
    artifact,
    beliefs,
    expired,
    find,
    formation,
    key,
    knowledge,
    lab,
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
from .domain.history import ContentError, LegacyProject
from .ports import (
    ApprovedReadStore,
    Authorize,
    BindInvestigation,
    BindReading,
    CheckClaim,
    Collect,
    CommercialIndex,
    Decide,
    FileSource,
    FormKnowledge,
    HistoryStore,
    PlanCollection,
    PrepareReading,
    ProjectStore,
    RunMethod,
    Search,
    SourceMonitor,
    ValidationStore,
)


def create(store: ProjectStore, project: Project, name: str, instructions: str):
    state = {
        "tenant": project.tenant_id,
        "id": project.project_id,
        "name": title(name),
        "revision": 1,
        "settings_revision": 1,
        "updated": now(),
        "instructions": text(instructions, 4000, blank=True),
        "files": [],
        "chats": [],
        "artefacts": [],
    }
    store.commit(project, state, 0)
    return state


def project_snapshot(project, store: HistoryStore, authorize, action, payload):
    """Authorise the requested scope again before returning history or exporting data."""
    actor = authorize()

    def check():
        if actor != authorize():
            raise PermissionError("Project access changed.")

    if action == "open":
        try:
            result = {"state": store.read(project)}
        except LegacyProject:
            result = {"legacy": store.legacy_preview(project)}
    elif action == "upgrade-project":
        if not isinstance(payload, dict) or set(payload) != {"baseline"}:
            raise ValueError("Review the unverified baseline first.")
        store.upgrade(project, payload["baseline"], check)
        result = {"state": store.read(project)}
    else:
        keys = {"revision", "file"} if action == "download" else {"revision"}
        if (
            not isinstance(payload, dict)
            or set(payload) != keys
            or type(payload["revision"]) is not int
        ):
            raise ValueError("Supply the current project revision.")
        if action == "download":
            result = store.download(project, payload["revision"], payload["file"])
        elif action == "settings-history":
            revision, history = store.settings_history(project)
            if revision != payload["revision"]:
                raise ValueError("Project changed. Reload before reading history.")
            result = {"revision": revision, "history": history}
        elif action == "export":
            state = store.read(project)
            if state["revision"] != payload["revision"]:
                raise ValueError("Project changed. Reload before exporting.")
            result = {"state": state}
        else:
            raise PermissionError
    check()
    return result


ACTIONS = {
    "settings": ("prepare", {"name", "instructions"}),
    "acknowledge-source": ("prepare", {"event", "case"}),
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
    _commit(project, store, state, revision, _same_actor(actor, authorize))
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
        reviews[key] = {
            "value": value,
            "at": now(),
            "settings_revision": state["settings_revision"],
        }
    item["review"] = reviews.get(key)
    # Restore the original search order on ties, including when clearing a review.
    result["matches"].sort(key=review_rank)
    actor = authorize()
    _commit(project, store, state, query["revision"], _same_actor(actor, authorize))
    return {"state": state, "preview": result}


def _same_actor(actor, authorize, *args):
    def check():
        if authorize(*args) != actor:
            raise PermissionError("Project access changed.")

    return check


def _commit(project, store, state, revision, check_access):
    state.update(updated=now(), revision=revision + 1)
    store.commit(project, state, revision, authorize=check_access)


def knowledge_view(project, state, build: CommercialIndex, today):
    if (state["tenant"], state["id"]) != (project.tenant_id, project.project_id):
        raise PermissionError("Project unavailable")
    active = lab.current_cases(state)
    investigations = [item for item in state["artefacts"] if item["id"] in active]
    knowledge = beliefs.project(state, build(project, investigations, state["files"], today))
    return {**knowledge, "drafts": formation.project(state, knowledge)}


def write_knowledge(
    project: Project, store: ProjectStore, authorize, build: CommercialIndex, today, action, payload
):
    actor = authorize()
    fields = (beliefs.FIELDS | formation.FIELDS)[action]
    if action == "save-belief" and isinstance(payload, dict) and "draft" in payload:
        fields = fields | {"draft"}
    if not isinstance(payload, dict) or set(payload) != fields | {"revision"}:
        raise ValueError("Unexpected knowledge fields.")
    state = store.read(project)
    revision = payload["revision"]
    if type(revision) is not int or revision != state["revision"]:
        raise ValueError("Project changed. Reload to review its evidence.")
    projection = knowledge_view(project, state, build, today)
    if action in formation.FIELDS:
        identity = formation.resolve(state, projection, actor, payload)
    else:
        identity = beliefs.append(state, projection, actor, action, payload)
    if actor != authorize():
        raise PermissionError("Project access changed.")
    _commit(project, store, state, revision, _same_actor(actor, authorize))
    return {"state": state, "entry": identity}


def change(
    project: Project,
    store: ProjectStore,
    authorize: Authorize,
    run: RunMethod,
    decide: Decide,
    action: str,
    payload: dict,
    *,
    monitor: SourceMonitor | None = None,
    form: FormKnowledge | None = None,
    index: CommercialIndex | None = None,
):
    permission, keys = ACTIONS[action]
    actor = authorize(permission)
    check_access = _same_actor(actor, authorize, permission)
    if not isinstance(payload, dict) or set(payload) != keys | {"revision"}:
        raise ValueError("Unexpected project fields")
    state = store.read(project)
    revision = payload["revision"]
    if type(revision) is not int or revision != state["revision"]:
        raise ValueError("This project has changed. Reload to see the latest version.")
    if action == "observe":
        return acquire(project, store, authorize, actor, run, state, payload, form)
    chats = state["chats"]
    chat = None
    saved = None
    if action == "settings":
        state.update(
            settings_revision=revision + 1,
            name=title(payload["name"]),
            instructions=text(payload["instructions"], 4000, blank=True),
        )
    elif action == "upload":
        incoming = knowledge(payload["name"], payload["text"])
        if monitor:
            result = monitor.check(
                state["files"], incoming, lab.current_cases(state), lab.bindings(state)
            )
            state.setdefault("source_checks", []).append(
                dict(
                    result,
                    id=key(),
                    actor=actor,
                    file=incoming["id"],
                    settings_revision=state["settings_revision"],
                    recorded=now(),
                    revision=revision + 1,
                )
            )
        state["files"].append(incoming)
        if monitor and index and state.get("beliefs"):
            projection = knowledge_view(project, state, index, monitor.today)
            formation.source_changed(state, projection, incoming["id"])
        if payload["text"] != incoming["text"]:
            incoming["_original"] = payload["text"]
    elif action == "acknowledge-source":
        if not monitor:
            raise PermissionError
        lab.acknowledge(
            state, monitor.eligible(state["files"]), actor, payload["event"], payload["case"]
        )
    else:
        if payload["chat"] is None and action != "rename":
            chat = new_chat("")
        else:
            chat = find(chats, payload["chat"])
            chats.remove(chat)
        previous = chat.get("plan")
        basis_inputs = None
        if action in {"message", "investigate", "save-plan"}:
            # A save targets the current chat even when opened from an older artefact.
            # Only the first turn imports assumptions from a selected plan.
            if not previous and payload.get("basis") is not None:
                basis_plan = find(state["artefacts"], payload["basis"])
                if basis_plan["kind"] != "plan":
                    raise ValueError("Only a saved plan can supply assumptions")
                basis_inputs = basis_plan["data"]["inputs"]
            pinned = previous["inputs"] if previous else basis_inputs
            if pinned is not None:
                check_access = _same_actor(actor, authorize, permission, pinned["method"])
                check_access()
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
                basis_inputs=basis_inputs,
            )
            # Follow-ups inherit the saved plan, even after project defaults change.
            if not previous:
                chat["settings_revision"] = state["settings_revision"]
            chat["context"] = {
                **context,
                "route": decision,
                "settings_revision": chat.get("settings_revision"),
            }
            plan = run("plan", {"fields": fields})
            proposal = None
            if action == "investigate":
                authorize("prepare")
                proposal = run("investigator", plan)
                chat["context"]["agent"] = proposal["model"]
            chat["engine"] = "agent" if proposal else "rules"
            chat["plan"] = plan
            chat["name"] = chat["name"] or message.splitlines()[0][:72]
            chat["messages"].append(
                {
                    "role": "user",
                    "text": message,
                    "created": now(),
                    "settings_revision": chat.get("settings_revision"),
                }
            )
            if plan["ready"]:
                saved = artifact(
                    chat, "plan", plan["inputs"]["product"] + " · " + plan["method"], plan
                )
            chat["messages"].append(
                {
                    "role": "assistant",
                    "settings_revision": chat.get("settings_revision"),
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
            if not chat.get("plan"):
                chat["settings_revision"] = state["settings_revision"]
            chat.pop("context", None)
            chat["plan"] = plan
            name = (plan["inputs"]["product"] or "Draft") + " · " + plan["method"]
            saved = artifact(chat, "plan", name, plan)
        if saved:
            saved["settings_revision"] = chat.get("settings_revision")
            _attach(state, chat, saved, activity=action == "save-plan")
        chat["updated"] = now()
        chats.insert(0, chat)
    check_access()
    _commit(project, store, state, revision, check_access)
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
                "settings_revision": saved["settings_revision"],
                "text": "Saved " + saved["name"],
                "created": now(),
                "artefact": saved["id"],
            }
        )


def acquire(project, store, authorize, actor, run, state, payload, form=None):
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
        event["settings_revision"] = state["settings_revision"]
        if report:
            if chat:
                chats.remove(chat)
            else:
                chat = new_chat("")
            chat_id = chat["id"]
            saved = artifact(chat, "investigation", report["comparison"]["target"], report)
            saved["settings_revision"] = state["settings_revision"]
            saved["parent"] = parent
            event["artefact"] = saved["id"]
            report["acquisition"] = event
            _attach(state, chat, saved, activity=True)
            chat["updated"] = now()
            chats.insert(0, chat)
        state.setdefault("observations", []).append(event)
        if form:
            formation.collect(state, event, form)
    if authorize("import") != actor:
        raise PermissionError("Project access changed during collection.")
    if not duplicate:
        _commit(project, store, state, payload["revision"], _same_actor(actor, authorize, "import"))
    return {
        "state": state,
        "chat": chat_id,
        "artefact": event["artefact"],
        "attempt": event["id"],
        "duplicate": duplicate,
    }


@dataclass(frozen=True)
class _Preview:
    project: Project
    actor: str
    revision: int
    expires: float
    artefact: str | None
    basis: str
    plan: dict
    context: str | None


class _ApprovedReads:
    """Single-process pilot. Reserve one read on disk before entering the connector."""

    def __init__(self, store: ApprovedReadStore, plan, collect):
        self.store = store
        self.plan = plan
        self.collect = collect
        self.previews = {}
        self.running = set()
        self.lock = RLock()

    def dispatch(self, project, authorize, action, payload, credentials=None, *, context=None):
        fields = {
            "plan": self.fields,
            "approve": {"revision", "id", "approve"},
            "close": {"revision", "id"},
        }
        if (
            not isinstance(payload, dict)
            or set(payload) != fields[action]
            or type(payload["revision"]) is not int
        ):
            raise ValueError("Unexpected acquisition fields.")
        actor = authorize()

        check_access = _same_actor(actor, authorize)

        def deliver(result):
            # Approval and closure both commit before returning project data.
            check_access()
            return result

        state = self.store.read(project)
        revision = payload["revision"]
        if action == "approve":
            if payload["approve"] is not True or self.collect is None:
                raise PermissionError
            # A lost HTTP response must never trigger a second provider request.
            for row in state.get(self.ledger, []):
                if (
                    row["id"] == payload["id"]
                    and row["actor"] == actor
                    and row["revision"] == revision
                ):
                    return deliver({"state": state, "receipt": row, "duplicate": True})
        if revision != state["revision"]:
            raise ValueError("Project changed. Reload and review the request again.")
        if action == "plan":
            return deliver(self._preview(project, actor, state, payload, context))
        identity = observations.identifier(payload["id"])
        if action == "close":
            with self.lock:
                row = find(state.get(self.ledger, []), identity)
                if row["actor"] != actor or row["status"] != "pending" or identity in self.running:
                    raise ValueError("Only an interrupted request can be closed.")
                row.update(
                    status="unknown",
                    finished=now(),
                    reason="Closed without a verified outcome. No request was repeated.",
                )
                check_access()
                _commit(project, self.store, state, revision, check_access)
                return deliver({"state": state, "receipt": row})
        with self.lock:
            preview = self.previews.get(identity)
            if (
                not preview
                or preview.project != project
                or preview.actor != actor
                or preview.context != context
                or preview.revision != revision
                or preview.expires <= monotonic()
            ):
                raise ValueError("Preview expired or unavailable. Review the request again.")
            del self.previews[identity]
            item_id, plan = preview.artefact, preview.plan
            binding = self._bind(state, preview, credentials)
            if plan["day"] != now()[:10]:
                raise ValueError("Date changed. Review the request again.")
            receipt = {
                "schema": self.schema,
                "settings_revision": state["settings_revision"],
                "id": identity,
                "artefact": item_id,
                "origin": self.origin,
                "revision": revision,
                "actor": actor,
                "plan": plan,
                "approved": now(),
                "status": "pending",
                "basis": preview.basis,
                "purpose": "project_review",
                "permission": self.permission,
            }
            state.setdefault(self.ledger, []).append(receipt)
            check_access()
            _commit(project, self.store, state, revision, check_access)
            self.running.add(identity)
        try:
            return deliver(self._execute(project, check_access, receipt, binding, monotonic()))
        finally:
            with self.lock:
                self.running.discard(identity)

    def _execute(self, project, check_access, receipt, binding, started):
        run, meter = binding
        result = {}
        try:
            check_access()
            result = run(check_access)
            elapsed = round((monotonic() - started) * 1000)
            return self._finish(project, check_access, receipt["id"], elapsed, result)
        except (PermissionError, ContentError) as error:
            # Only metered readers can account for a request interrupted by revocation.
            # All connectors can report completed usage if content verification fails.
            if isinstance(error, PermissionError) and meter is None:
                raise
            usage = meter() if meter else result.get("usage", {})
            self.store.discard_pending_read(
                project, self.ledger, receipt, usage, round((monotonic() - started) * 1000)
            )
            raise

    def _issue(self, project, actor, state, item_id, basis, plan, context):
        identity = key()
        with self.lock:
            clock = monotonic()
            self.previews = {k: v for k, v in self.previews.items() if v.expires > clock}
            if len(self.previews) >= 128:
                self.previews.pop(next(iter(self.previews)))
            self.previews[identity] = _Preview(
                project,
                actor,
                state["revision"],
                clock + 300,
                item_id,
                basis,
                deepcopy(plan),
                context,
            )
        return {**plan, "id": identity, "expires_seconds": 300}

    def _finish(self, project, check_access, identity, elapsed, result):
        # Merge into the latest manifest after I/O. Only retry the local write.
        for attempt in range(3):
            check_access()
            state = self.store.read(project)
            row = find(state[self.ledger], identity)
            self._apply(state, row, result)
            row.update(elapsed_ms=elapsed, finished=now())
            check_access()
            revision = state["revision"]
            try:
                _commit(project, self.store, state, revision, check_access)
            except ContentError:
                raise
            except ValueError:
                check_access()
                if attempt == 2 or self.store.read(project)["revision"] == revision:
                    raise
            else:
                return {"state": state, "receipt": row, "duplicate": False}


class Acquisitions(_ApprovedReads):
    ledger = "collections"
    schema = "collection/v1"
    origin = "merchant_reference"
    permission = "public_read_approved"
    fields = frozenset({"revision", "artefact", "details", "goal"})

    def __init__(self, store: ApprovedReadStore, plan: PlanCollection, collect: Collect | None):
        super().__init__(store, plan, collect)

    def _preview(self, project, actor, state, payload, context):
        item = memory.observation(state, payload["artefact"])
        history = [r for r in state.get(self.ledger, []) if r["artefact"] == item["id"]]
        plan = self.plan(item["data"], history, payload["details"], payload["goal"], now()[:10])
        if plan["action"] != "read":
            return plan
        if self.collect is None:
            return {
                **plan,
                "action": "preview",
                "reason": "Visitor demo only. The personal workspace can request a public variant.",
            }
        return self._issue(
            project, actor, state, item["id"], observations.digest(item["data"]), plan, context
        )

    def _bind(self, state, preview, credentials):
        item = memory.observation(state, preview.artefact)
        if observations.digest(item["data"]) != preview.basis:
            raise ValueError("Evidence changed. Review the request again.")
        return (lambda check: self.collect(item["data"], preview.plan)), None

    def _apply(self, state, row, result):
        item = find(state["artefacts"], row["artefact"])
        outcome = result
        if (
            observations.superseded(state, item["id"])
            or observations.digest(item["data"]) != row["basis"]
        ):
            outcome = {
                "status": "discarded",
                "reason": "The original observation changed during collection.",
                "usage": result["usage"],
            }
        elif len(json.dumps(result).encode()) > 64000:
            outcome = {
                "status": "failed",
                "reason": "Merchant result exceeds the local receipt limit.",
                "usage": result["usage"],
            }
        row.update(outcome)
        if row["status"] == "observed":
            row["source_revision"] = observations.digest(row["offer"])


class ResearchProbes(_ApprovedReads):
    """Probe approval starts from a question, without assuming any answer exists."""

    def __init__(self, store: ApprovedReadStore, plan, collect, form: FormKnowledge | None = None):
        super().__init__(store, plan, collect)
        self.form = form

    ledger = "probes"
    schema = "probe/v1"
    origin = "research_probe"
    permission = "provider_request_approved"
    fields = frozenset({"revision", "chat", "probe"})

    def _preview(self, project, actor, state, payload, context):
        if payload["chat"] is not None:
            find(state["chats"], payload["chat"])
        if any(row["status"] == "pending" for row in state.get(self.ledger, [])):
            raise ValueError("Inspect the pending probe receipt before another provider request.")
        plan = self.plan(payload["probe"])
        basis = observations.digest([plan[k] for k in ("channel", "market", "question")])
        repetition = 1 + sum(row["basis"] == basis for row in state.get(self.ledger, []))
        plan.update(chat=payload["chat"], repetition=repetition, day=now()[:10])
        return self._issue(project, actor, state, None, basis, plan, context)

    def _bind(self, state, preview, credentials):
        return self.collect(preview.plan, credentials), None

    def _apply(self, state, row, result):
        plan = row["plan"]
        report = result.get("report")
        status = result["status"]
        reason = result.get("reason", "")
        held = result.get("quarantine")
        if len(json.dumps(result).encode()) > 100_000:
            status, reason = "failed", "Answer exceeded the project capture limit."
            report = held = None
        kind = "responses" if plan["provider"] == "openai" else "serpapi"
        capture = (report or held or {}).get("capture")
        if capture and any(
            event["source_id"] == observations.digest([kind, capture["reference"]])
            for event in state.get("observations", [])
        ):
            status, reason = "failed", "Provider returned an already recorded run."
            report = held = capture = None
        if held:
            row["quarantine"] = held
        if not capture:
            capture = {
                "market": plan["market"],
                "surface": plan["surface"],
                "captured": row["approved"][:10],
                "question": plan["question"],
            }
        meta = {
            "id": row["id"],
            "origin": self.origin,
            "status": status,
            "reason": reason,
            "permission": "authorised",
            "session": plan["conditions"],
            "repetition": plan["repetition"],
            "frame": "Analyst-approved research questions",
            "limitations": "Single provider run. No evidence of population demand.",
        }
        event, _ = observations.prepare(state, row["actor"], meta, kind, capture, report, None)
        event["settings_revision"] = row.get("settings_revision")
        event["probe"] = row["id"]
        if report:
            chat_id = plan["chat"]
            chats = state["chats"]
            chat = find(chats, chat_id) if chat_id else new_chat("")
            if chat_id:
                chats.remove(chat)
            saved = artifact(chat, "investigation", plan["target"], report)
            saved["settings_revision"] = row.get("settings_revision")
            saved["parent"] = None
            row["artefact"] = event["artefact"] = saved["id"]
            report["acquisition"] = event
            _attach(state, chat, saved, activity=True)
            chat["updated"] = now()
            chats.insert(0, chat)
        state.setdefault("observations", []).append(event)
        if self.form:
            formation.collect(state, event, self.form)
        row.update(status=status, reason=reason, usage=result["usage"])


def review_evidence(project, store, authorize, action, payload, check):
    """Append local judgements. No provider request, change of capture or promotion."""
    actor = authorize()
    if not isinstance(payload, dict) or set(payload) != {"revision", "id", "review"}:
        raise ValueError("Expected a review of one project item.")
    state = store.read(project)
    revision = payload["revision"]
    if type(revision) is not int or revision != state["revision"]:
        raise ValueError("Project changed. Reload before reviewing.")
    identity = observations.identifier(payload["id"])
    fields = payload["review"]
    stamp = {"actor": actor, "recorded": now(), "settings_revision": state["settings_revision"]}
    if action == "resolve":
        receipt = find(state.get("probes", []), identity)
        if not receipt.get("quarantine") or receipt.get("resolution"):
            raise ValueError("Only an outstanding held answer can be reviewed.")
        if fields not in ("exclude", "retest"):
            raise ValueError("Keep excluded or request a new test.")
        receipt["resolution"] = {**stamp, "decision": fields}
    elif action == "cite":
        item = find(state["artefacts"], identity)
        if item["kind"] != "investigation" or observations.superseded(state, identity):
            raise ValueError("Review a current answer.")
        result = check(item["data"]["capture"], state["files"], fields)
        source = find(state["files"], result["file"])
        state.setdefault("citation_reviews", []).append(
            {
                **result,
                **stamp,
                "artefact": identity,
                "basis": observations.digest(item["data"]),
                "file_revision": observations.digest(source["text"]),
            }
        )
    else:
        raise ValueError("Unknown review operation.")
    if authorize() != actor:
        raise PermissionError
    _commit(project, store, state, revision, _same_actor(actor, authorize))
    return {"state": state}


class _EvidenceReads(_ApprovedReads):
    fields = frozenset({"revision", "artefact", "selection", "engine"})

    def _item(self, state, identity):
        item = find(state["artefacts"], identity)
        if item["kind"] != "investigation" or observations.superseded(state, identity):
            raise ValueError("Choose a current investigation.")
        return item

    def _preview(self, project, actor, state, payload, context):
        if any(row["status"] == "pending" for row in state.get(self.ledger, [])):
            raise ValueError("Resolve the pending evidence check first.")
        identity = observations.identifier(payload["artefact"])
        case, plan, basis = self._prepare(state, identity, payload["selection"], payload["engine"])
        preview = self._issue(project, actor, state, identity, basis, plan, context)
        return {**preview, "evidence": case}

    def _apply(self, state, row, result):
        if result["status"] == "discarded":
            row.update(result)
            return
        try:
            self._verify(state, row["artefact"], row["plan"], row["basis"])
        except (ValueError, PermissionError):
            row.update(
                status="discarded",
                reason="The source or answer changed during review.",
                usage=result.get("usage"),
            )
            return
        row.update(result)


class CitationChecks(_EvidenceReads):
    """Independent claim checks have their own receipts and never change evidence."""

    ledger = "citation_checks"
    schema = "citation-check/v1"
    origin = "independent_reader"
    permission = "check_approved"

    def __init__(self, store: ApprovedReadStore, plan: PrepareReading, collect: BindReading):
        super().__init__(store, plan, collect)

    def _prepare(self, state, identity, selection, engine):
        item = self._item(state, identity)
        case, config = self.plan(item["data"]["capture"], state["files"], selection, engine)
        source = find(state["files"], selection["file"])
        plan = {
            **config,
            "engine": engine,
            "claim": case["claim"],
            "product": case["product"],
            "captured": case["captured"],
            "market": case["market"],
            "answer_revision": observations.digest(item["data"]),
            "citation": selection["citation"],
            "file": source["id"],
            "file_revision": observations.digest(source["text"]),
            "day": now()[:10],
        }
        basis = observations.digest(
            [identity, item["data"], plan["file_revision"], plan["file"], plan["citation"], case]
        )
        return case, plan, basis

    def _verify(self, state, identity, plan, basis):
        selection = {k: plan[k] for k in ("claim", "file", "citation")}
        case, current, digest = self._prepare(state, identity, selection, plan["engine"])
        if digest != basis or current != plan:
            raise ValueError("The source or policy changed. Preview again.")
        return case

    def _bind(self, state, preview, credentials):
        case = self._verify(state, preview.artefact, preview.plan, preview.basis)
        run, usage = self.collect(preview.plan, case, credentials)

        def execute(check):
            check()
            # Approval committed a pending receipt. A rollback may have changed the reader since.
            latest = self.store.read(preview.project)
            try:
                self._verify(latest, preview.artefact, preview.plan, preview.basis)
            except (ValueError, PermissionError):
                return {
                    "status": "discarded",
                    "reason": "Evidence or reader changed. No request was sent.",
                    "usage": {"requests": 0},
                }
            return run()

        return execute, usage


class EvidenceInvestigations(_EvidenceReads):
    """Reserve one scoped roster. Keep source digests in the receipt, not page copies."""

    ledger = "evidence_runs"
    schema = "evidence-run/v1"
    origin = "evidence_investigator"
    permission = "investigation_approved"

    def __init__(self, store: ApprovedReadStore, plan: PrepareReading, collect: BindInvestigation):
        super().__init__(store, plan, collect)

    def _prepare(self, state, identity, selection, engine):
        item = self._item(state, identity)
        evidence, config = self.plan(item["data"]["capture"], state["files"], selection, engine)
        sources = []
        for entry in evidence["sources"]:
            source = {k: v for k, v in entry.items() if k != "passage"}
            source["file_revision"] = observations.digest(
                find(state["files"], entry["file"])["text"]
            )
            sources.append(source)
        plan = {
            **evidence,
            **config,
            "engine": engine,
            "sources": sources,
            "day": now()[:10],
            "answer_revision": observations.digest(item["data"]),
        }
        return evidence, plan, observations.digest([identity, plan])

    def _verify(self, state, identity, plan, basis):
        selection = {k: plan[k] for k in ("claim", "product")}
        evidence, current, digest = self._prepare(state, identity, selection, plan["engine"])
        if basis != digest or current != plan:
            raise ValueError("The evidence changed. Preview again.")
        return evidence

    def _bind(self, state, preview, credentials):
        evidence = self._verify(state, preview.artefact, preview.plan, preview.basis)
        run, usage = self.collect(preview.plan, evidence, credentials)

        def execute(check):
            def check_step():
                check()
                latest = self.store.read(preview.project)
                self._verify(latest, preview.artefact, preview.plan, preview.basis)

            try:
                return run(check_step)
            except ValueError:
                return {
                    "status": "discarded",
                    "reason": "Evidence changed. Check provider usage before restarting.",
                    "usage": usage(),
                }

        return execute, usage

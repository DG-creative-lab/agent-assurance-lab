"""Composition root. Only this module wires concrete plugins to application services."""

from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from importlib.resources import files
from typing import TYPE_CHECKING

from .evidence.adapters.memory import MemoryRecords
from .evidence.adapters.recording import parse_recording, render_review
from .evidence.application import Evidence, read_record
from .evidence.ports import AuthorisedRecords
from .experiments.adapters.memory import MemoryStudies
from .experiments.adapters.offline import RULES, recorded_shortlist
from .experiments.application import Experiments
from .experiments.domain import Action, Scenario, StudyKey, Trial
from .experiments.ports import Runner, StudyAccess
from .plugins.ai_visibility.manifest import MANIFEST as VISIBILITY
from .plugins.recommendation_fit.manifest import MANIFEST as FIT
from .workspace.adapters.memory import MemoryProjectAccess
from .workspace.application import (
    ListProjectPlugins,
    authorise_evidence,
    authorise_study,
    require_identity,
)
from .workspace.domain import Membership, Operation, Project, Role, VerifiedIdentity
from .workspace.ports import AssignedAccess, CurrentIdentity, ProjectAccess

if TYPE_CHECKING:
    from .projects.ports import WorkspaceStore
    from .workspace.adapters.postgres import ConnectionPool

INSTALLED = (VISIBILITY, FIT)


def passage_skill():
    from .harness.adapters.skills import packaged_skill

    return packaged_skill(files("assurance_lab.commerce").joinpath("skills", "assess-passage"))


def _preview_workspace() -> tuple[VerifiedIdentity, MemoryProjectAccess]:
    avery = VerifiedIdentity("preview", "avery", datetime.now(UTC) + timedelta(hours=1))
    north, south = Project("north", "pilot"), Project("south", "pilot")
    access = MemoryProjectAccess(
        people={("preview", "avery"): "p1", ("preview", "blair"): "p2"},
        memberships=[
            Membership("north", "p1", Role.ANALYST),
            Membership("north", "p2", Role.REVIEWER),
            Membership("south", "p1", Role.REVIEWER),
        ],
        projects={north, south},
        entitlements={
            "north": frozenset({VISIBILITY.plugin_id}),
            "south": frozenset({VISIBILITY.plugin_id, FIT.plugin_id}),
        },
        settings={
            north: frozenset({VISIBILITY.plugin_id}),
            south: frozenset({FIT.plugin_id}),
        },
    )
    return avery, access


def preview_catalogue() -> ListProjectPlugins:
    avery, access = _preview_workspace()
    return ListProjectPlugins(lambda: avery, access, INSTALLED)


def postgres_catalogue(identity: CurrentIdentity, pool: "ConnectionPool") -> ListProjectPlugins:
    from .workspace.adapters.postgres import PostgresProjectAccess

    return ListProjectPlugins(identity, PostgresProjectAccess(pool), INSTALLED)


def memory_evidence(identity: CurrentIdentity, access: MemoryProjectAccess) -> Evidence:
    records = MemoryRecords()

    @contextmanager
    def open_records(project: Project, *, import_plugin: str | None):
        actor = require_identity(identity, project)
        scope = access.resolve(actor.issuer, actor.subject, project)
        person, method = authorise_evidence(project, scope, INSTALLED, import_plugin)
        yield AuthorisedRecords(records, person, method)

    return Evidence(open_records)


def postgres_evidence(identity: CurrentIdentity, pool: "ConnectionPool") -> Evidence:
    from .evidence.adapters.postgres import PostgresRecords
    from .workspace.adapters.postgres import project_connection, resolve_scope

    @contextmanager
    def open_records(project: Project, *, import_plugin: str | None):
        actor = require_identity(identity, project)
        with project_connection(
            pool, actor.issuer, actor.subject, project, read_only=import_plugin is None
        ) as conn:
            scope = resolve_scope(conn, actor.issuer, actor.subject, project)
            person, method = authorise_evidence(project, scope, INSTALLED, import_plugin)
            yield AuthorisedRecords(PostgresRecords(conn), person, method)

    return Evidence(open_records)


def preview_evidence(*recordings: str) -> str:
    actor, access = _preview_workspace()
    evidence = memory_evidence(lambda: actor, access)
    project = Project("north", "pilot")
    if not recordings:
        sample = files("assurance_lab.evidence.adapters").joinpath("decaf.json")
        recordings = (sample.read_text(encoding="utf-8"),)
    references = [
        evidence.import_answer(project, VISIBILITY.plugin_id, parse_recording(text))
        for text in recordings
    ]
    actor = VerifiedIdentity("preview", "blair", actor.expires_at)
    return "\n\n".join(
        render_review(evidence.review(project, ref)) for ref in dict.fromkeys(references)
    )


def _study_access(identity, project, key, action, resolve, review, studies):
    """Translate workspace authority and the evidence projection to experiment ports."""
    if key.project != project:
        raise PermissionError("Study unavailable")
    operation = {
        Action.PREPARE: Operation.PREPARE_STUDY,
        Action.RUN: Operation.REQUEST_OFFLINE_RUN,
        Action.READ: Operation.VIEW_REPORT,
    }[action]

    def authority():
        actor = require_identity(identity, project)
        scope = resolve(actor.issuer, actor.subject, project)
        return authorise_study(project, scope, INSTALLED, key.plugin_id, operation)

    person, version = authority()

    def recheck():
        if authority() != (person, version):
            raise PermissionError("Study authority changed")

    def read_source(reference, expected_version):
        item = review(project, reference).observation
        if item.reference != reference or item.plugin_version != expected_version:
            raise PermissionError("Evidence unavailable")
        source = item.source
        return Scenario(source.prompt, source.answer, source.shortlist)

    return StudyAccess(studies, person, version, read_source, recheck)


def memory_experiments(
    identity: CurrentIdentity,
    access: MemoryProjectAccess,
    evidence: Evidence,
    runner: Runner = recorded_shortlist,
) -> Experiments:
    studies = MemoryStudies()

    @contextmanager
    def open_study(project: Project, key: StudyKey, action: Action):
        with studies.transaction() as staged:
            yield _study_access(
                identity, project, key, action, access.resolve, evidence.review, staged
            )

    return Experiments(open_study, runner, RULES)


def postgres_experiments(
    identity: CurrentIdentity, pool: "ConnectionPool", runner: Runner = recorded_shortlist
) -> Experiments:
    from functools import partial

    from .evidence.adapters.postgres import PostgresRecords
    from .experiments.adapters.postgres import PostgresStudies
    from .workspace.adapters.postgres import project_connection, resolve_scope

    @contextmanager
    def open_study(project: Project, key: StudyKey, action: Action):
        actor = require_identity(identity, project)
        with project_connection(
            pool, actor.issuer, actor.subject, project, read_only=action is Action.READ
        ) as conn:
            yield _study_access(
                identity,
                project,
                key,
                action,
                partial(resolve_scope, conn),
                partial(read_record, PostgresRecords(conn)),
                PostgresStudies(conn),
            )

    return Experiments(open_study, runner, RULES)


def preview_experiment() -> str:
    actor, access = _preview_workspace()
    project = Project("north", "pilot")
    evidence = memory_evidence(lambda: actor, access)
    sample = files("assurance_lab.evidence.adapters").joinpath("decaf.json")
    source = parse_recording(sample.read_text(encoding="utf-8"))
    ref = evidence.import_answer(project, VISIBILITY.plugin_id, source)
    engine = memory_experiments(lambda: actor, access, evidence)
    key = StudyKey(project, VISIBILITY.plugin_id, "decaf")
    target = "Orchard Decaf, 10 pods"
    plan = engine.prepare(project, key, (Trial("shortlist", ref, target),), "exact-mention/v1")
    engine.run(project, key, "shortlist")
    alternative = engine.rescore(project, key, "first-position/v1")
    actor = VerifiedIdentity("preview", "blair", actor.expires_at)
    original = engine.replay(project, key, plan.evaluator)
    return "\n".join(
        [
            f"Offline experiment · {plan.protocol} · {project.tenant_id} / {project.project_id}",
            f"Synthetic answer · {ref.source_id} · revision {ref.revision}",
            f"Target · {target}",
            f"Visible shortlist · {' → '.join(source.shortlist)}",
            f"Assigned {original.assigned} · Attempts {original.attempts} · Unknown {original.unknown}",
            f"Exact mention · {original.matches}/{original.eligible} · replay verified",
            f"First position · {alternative.matches}/{alternative.eligible} · scored separately",
            "The target appeared second. Hidden candidates, suitability and purchase remain unknown.",
        ]
    )


def commerce_dispatch(identity: CurrentIdentity, access: ProjectAccess, project: Project):
    """Bind the selected project server-side. Neither evidence nor a browser grants authority."""
    from .workspace.domain import require_scope

    def resolve(operation):
        actor = require_identity(identity, project)
        return require_scope(
            project, access.resolve(actor.issuer, actor.subject, project), operation
        )

    return _commerce_dispatch(project, resolve)


def _commerce_dispatch(project, resolve):
    from .commerce.adapters.imports import published_case, read_case
    from .commerce.adapters.public_product import inspect_product
    from .commerce.adapters.search_console import performance
    from .commerce.adapters.shopify import read_snapshot
    from .commerce.adapters.simulator import baseline
    from .commerce.application import compare_routes, evaluate, investigate
    from .commerce.application.consideration import consideration_study, replay_study
    from .commerce.ports import Methods
    from .planning.application import draft
    from .plugins.ai_visibility.domain import included, mentioned
    from .plugins.recommendation_fit.domain import fits
    from .workspace.domain import available_plugins, require_scope

    def dispatch(path, payload):
        operation = (
            Operation.REQUEST_OFFLINE_RUN
            if path in {"/api/lab", "/api/routes", "/api/study", "/api/replay"}
            else Operation.VIEW_REPORT
        )
        scope = resolve(operation)
        enabled = available_plugins(INSTALLED, scope)
        methods = Methods(
            mentioned if VISIBILITY in enabled else None,
            included if VISIBILITY in enabled else None,
            fits if FIT in enabled else None,
        )
        if not enabled:
            raise PermissionError("No method available")
        if path == "/api/start":
            return {
                "case": investigate(*published_case(), methods),
                "methods": [p.name for p in enabled],
                "options": {p.plugin_id: p.name for p in enabled},
                "project": project.project_id,
                "tenant": project.tenant_id,
            }
        if path == "/api/study" and methods.fit and methods.inclusion:
            return consideration_study(payload)
        if path == "/api/replay" and methods.fit and methods.inclusion:
            return replay_study(payload)
        if path == "/api/product":
            require_scope(project, scope, Operation.IMPORT_EVIDENCE)
            return inspect_product(payload)
        if path == "/api/plan":
            require_scope(project, scope, Operation.PREPARE_STUDY)
            if (
                not isinstance(payload, dict)
                or "fields" not in payload
                or set(payload) - {"fields", "catalogue", "variant"}
            ):
                raise ValueError("Expected a plan and optional product")
            listing = None
            if payload.get("catalogue") is not None:
                require_scope(project, scope, Operation.IMPORT_EVIDENCE)
                public = inspect_product(payload["catalogue"])
                variants = public.pop("variants")
                match = next((v for v in variants if v["id"] == payload.get("variant")), None)
                if not match:
                    raise ValueError("Select an observed variant")
                listing = {**public, **match}
            return draft(
                project, payload["fields"], {p.plugin_id: p.name for p in enabled}, listing
            )
        if path == "/api/review":
            require_scope(project, scope, Operation.IMPORT_EVIDENCE)
            if not isinstance(payload, dict):
                raise ValueError("Expected investigation fields")
            fields = payload.copy()
            snapshot = fields.pop("shopify", None)
            if snapshot is not None and not methods.fit:
                raise PermissionError("Method unavailable")
            offer = read_snapshot(snapshot) if snapshot is not None else None
            return investigate(*read_case(fields), methods, offer)
        if path == "/api/traffic" and VISIBILITY in enabled:
            require_scope(project, scope, Operation.IMPORT_EVIDENCE)
            return {"origin": "aggregate_report", **performance(payload)}
        if (
            path == "/api/routes"
            and methods.fit
            and methods.inclusion
            and isinstance(payload, dict)
            and set(payload) == {"budget"}
        ):
            return compare_routes(payload["budget"])
        if path == "/api/lab" and payload == {}:
            return evaluate(methods, baseline)
        raise PermissionError("Unknown operation")

    return dispatch


def _project_readers(store, current_skill=None, configured=None):
    from .commerce.application.sufficiency import investigate_sources
    from .commerce.application.validator import TOOL, literal_reader, model_reader
    from .commerce.domain.sufficiency import prepare as prepare_investigation
    from .commerce.domain.validator import POLICY as READER_POLICY
    from .commerce.domain.validator import prepare as prepare_reading
    from .harness.adapters.live import MODEL, probe_key
    from .projects.application import CitationChecks, EvidenceInvestigations

    def reader_config(engine, *, has_sources=True):
        if configured is None and engine != "literal":
            raise PermissionError("Only offline checks are available.")
        if engine not in ("literal", "terra"):
            raise ValueError("Choose a supported reader.")
        live = engine == "terra" and has_sources
        config = {
            "plugin_id": VISIBILITY.plugin_id,
            "plugin_version": VISIBILITY.version,
            "policy": READER_POLICY,
            "model": MODEL if live else None,
            "funding": "offline",
        }
        if has_sources:
            config["tool"] = TOOL
        if live:
            skill = current_skill()
            config.update(
                funding="personal" if configured["openai"] else "own_key",
                skill=f"{skill.name}@{skill.version}",
                skill_sha256=skill.digest,
            )
        return config

    def plan_reading(capture, files, selection, engine):
        case = prepare_reading(capture, files, selection, datetime.now(UTC).date())
        return case, reader_config(engine)

    def plan_investigation(capture, files, selection, engine):
        evidence = prepare_investigation(capture, files, selection, datetime.now(UTC).date())
        config = reader_config(engine, has_sources=bool(evidence["sources"]))
        config["reader_policy"] = config.pop("policy")
        return evidence, config

    def bind_passage(plan, credentials):
        if plan["model"]:
            if configured is None:
                raise PermissionError
            from .harness.adapters.live import LiveModel

            skill = current_skill()
            if (plan["skill"], plan["skill_sha256"]) != (
                f"{skill.name}@{skill.version}",
                skill.digest,
            ):
                raise ValueError("Reader changed. Preview again.")
            model = LiveModel("openai", probe_key("openai", configured["openai"], credentials))
            reader = model_reader(model, skill.instructions)
        else:
            if credentials:
                raise PermissionError
            model = None
            reader = literal_reader

        attempts = 0

        def read(case):
            nonlocal attempts
            if model:
                attempts += 1
            return reader(case)

        def usage():
            return {**model.usage, "requests": attempts} if model else {"requests": 0}

        return read, model, usage

    def bind_investigation(plan, evidence, credentials):
        read, model, usage = bind_passage(plan, credentials)

        def execute(check):
            result = investigate_sources(evidence, read, check)
            result["usage"] = usage()
            if model:
                result["served_models"] = sorted(model.served_models)
            return result

        return execute, usage

    investigations = EvidenceInvestigations(store, plan_investigation, bind_investigation)

    def bind_reading(plan, case, credentials):
        read, model, usage = bind_passage(plan, credentials)

        def execute():
            result = read(case)
            result["usage"] = usage()
            if model:
                result["served_models"] = sorted(model.served_models)
            return result

        return execute, usage

    checks = CitationChecks(store, plan_reading, bind_reading)
    return checks, investigations


class HostedDispatch:
    """Application boundary for an authenticated host. No pilot data or provider wiring."""

    def __init__(
        self, *, identity: CurrentIdentity, access: AssignedAccess, store: "WorkspaceStore"
    ):
        from .workspace.application import WorkspaceAccess

        self.workspace = WorkspaceAccess(identity, access)
        if store is None:
            raise ValueError("Hosted access requires an explicit project store.")
        self.store = store
        self.checks, self.investigations = _project_readers(store)

    def __call__(self, path, payload, *, credentials=None):
        import re

        if credentials is not None or not isinstance(path, str):
            raise PermissionError
        listing = re.fullmatch(r"/api/t/([A-Za-z0-9_-]+)/projects", path)
        if listing and payload == {}:
            return self.workspace.directory(listing[1], self.store.summary)
        route = re.fullmatch(
            r"/api/t/([A-Za-z0-9_-]+)/p/([A-Za-z0-9_-]+)/([a-f0-9]{64})/([a-z-]+)", path
        )
        if not route:
            raise PermissionError("Workspace unavailable")
        tenant, project, context, action = route.groups()
        return self._dispatch(Project(tenant, project), context, action, payload)

    def queue_validation(self, project, context, payload):
        """Called by the trusted scheduler. Snapshot the exact claim before handing it off."""
        from .workspace.domain import QueuedValidation, available_plugins

        if not context:
            raise PermissionError
        actor = self.workspace.resolve(project, Operation.REQUEST_OFFLINE_RUN, context=context)
        if VISIBILITY not in available_plugins(INSTALLED, actor.scope):
            raise PermissionError
        if (
            not isinstance(payload, dict)
            or set(payload) != {"revision", "claim"}
            or type(payload["revision"]) is not int
            or not isinstance(payload["claim"], dict)
            or not all(
                isinstance(k, str) and isinstance(v, str) for k, v in payload["claim"].items()
            )
        ):
            raise ValueError("Supply a revision and a single claim.")
        return QueuedValidation(
            project,
            actor.scope.membership.person_id,
            actor.context,
            payload["revision"],
            tuple(payload["claim"].items()),
        )

    def execute(self, job):
        """The worker must resolve the original current session, never its own service identity."""
        from .workspace.domain import QueuedValidation

        if not isinstance(job, QueuedValidation) or not job.context or not job.person_id:
            raise PermissionError
        return self._dispatch(
            job.project,
            job.context,
            "validate",
            {"revision": job.revision, "claim": dict(job.claim)},
            expected_actor=job.person_id,
        )

    def _dispatch(self, project, context, action, payload, *, expected_actor=None):
        from .workspace.domain import available_plugins

        def check(operation=Operation.VIEW_EVIDENCE, method=None):
            current = self.workspace.resolve(project, operation, context=context)
            if expected_actor is not None and current.scope.membership.person_id != expected_actor:
                raise PermissionError
            if method is not None and method not in available_plugins(INSTALLED, current.scope):
                raise PermissionError
            return current

        actor = check()
        result = self._route(actor, check, action, payload)
        if isinstance(result, dict) and "state" in result:
            state = result["state"]
            if (state["tenant"], state["id"]) != (project.tenant_id, project.project_id):
                raise PermissionError
            _project_projection(result)
        check()
        return result

    def _route(self, actor, check, action, payload):
        from .commerce.domain.formation import review as form_knowledge
        from .commerce.domain.ontology import commercial_index, offer_file
        from .commerce.domain.routing import RULES
        from .commerce.domain.source_change import SourceMonitor
        from .commerce.domain.validation import possible_decisions, validate
        from .evaluation.application import platform
        from .evaluation.domain import RUNS, catalogue
        from .harness.domain import Policy, route
        from .projects.application import (
            MEMORY_FIELDS,
            change,
            check_claim,
            knowledge_view,
            project_snapshot,
            validation_action,
            write_knowledge,
        )
        from .projects.domain import beliefs, formation, lab
        from .workspace.domain import ExportGrant, PlatformGrant, available_plugins

        scope = actor.scope
        project = scope.project
        person = scope.membership.person_id
        enabled = available_plugins(INSTALLED, scope)
        options = {item.plugin_id: item.name for item in enabled}
        today = datetime.now(UTC).date()

        def permissions():
            current = check()
            grants = current.session.platform
            return catalogue(
                PlatformGrant.READ in grants,
                True,
                PlatformGrant.RUN in grants
                and scope.allows(Operation.REQUEST_OFFLINE_RUN)
                and VISIBILITY in enabled
                and FIT in enabled,
                scope.allows(Operation.PREPARE_STUDY) and VISIBILITY in enabled,
                scope.allows(Operation.IMPORT_EVIDENCE) and VISIBILITY in enabled,
            )

        if action == "catalogue" and payload == {}:
            return permissions()

        service = _commerce_dispatch(project, lambda operation: check(operation).scope)

        def run(method, data):
            if method == "product" or (
                method == "plan" and isinstance(data, dict) and data.get("catalogue") is not None
            ):
                check(Operation.IMPORT_EVIDENCE, FIT)
            return service("/api/" + method, data)

        if action in {"lab-recording", "lab-release"} or any(
            action in ops for ops in RUNS.values()
        ):

            def offline(method, data):
                check(Operation.REQUEST_OFFLINE_RUN)
                if method == "memory":
                    if data != {"mode": "rules"}:
                        raise PermissionError
                    return memory_experiment("rules")
                return run(method, data)

            def packaged_release():
                skill = passage_skill()
                return {
                    "name": skill.name,
                    "version": skill.version,
                    "digest": skill.digest,
                    "packaged": True,
                }

            return platform(
                action, payload, permissions, study_recording, packaged_release, offline
            )

        if action in {"open", "settings-history", "export", "download"}:
            if action == "open" and payload != {}:
                raise ValueError("Unexpected open fields.")

            def snapshot_access():
                current = check().scope
                if action == "settings-history" and not current.allows(
                    Operation.MANAGE_PROJECT_SETTINGS
                ):
                    raise PermissionError
                if action == "export" and not current.can_export(ExportGrant.PROJECT):
                    raise PermissionError
                if action == "download" and not current.can_export(ExportGrant.FILE):
                    raise PermissionError
                return person

            result = project_snapshot(project, self.store, snapshot_access, action, payload)
            if action == "open":
                if "legacy" in result:
                    raise PermissionError("A reviewed migration is required.")
                result["workspace"] = {
                    "tenant": project.tenant_id,
                    "project": project.project_id,
                    "methods": list(options.values()),
                    "options": options,
                    "connection": {"personal": False, "demo": False, "label": "Offline"},
                    "access": {
                        "context": actor.context,
                        "actor": person,
                        "settings": scope.allows(Operation.MANAGE_PROJECT_SETTINGS),
                        "prepare": scope.allows(Operation.PREPARE_STUDY) and bool(enabled),
                        "validate": scope.allows(Operation.REQUEST_OFFLINE_RUN)
                        and VISIBILITY in enabled,
                        "upload": scope.allows(Operation.IMPORT_EVIDENCE) and VISIBILITY in enabled,
                        "shopify": scope.allows(Operation.IMPORT_EVIDENCE) and FIT in enabled,
                        "download": scope.can_export(ExportGrant.FILE),
                        "export": scope.can_export(ExportGrant.PROJECT),
                    },
                }
            return result

        if action == "lab-history":
            state = self.store.read(project)
            if payload != {"revision": state["revision"]}:
                raise ValueError("Project changed. Reload to see its latest activity.")
            return {
                "revision": state["revision"],
                "events": lab.history(state),
                **lab.inbox(state, SourceMonitor(today).eligible(state["files"])),
                "current": list(lab.current_cases(state)),
                "knowledge": knowledge_view(project, state, commercial_index, today),
            }

        def offline_access():
            check(Operation.REQUEST_OFFLINE_RUN, VISIBILITY)
            return person

        if action == "validate" or action in MEMORY_FIELDS:
            offline_access()

            def check_sources(claim, count, files):
                offline_access()
                result = validate(claim, count, files, today)
                offline_access()
                return result

            if action == "validate":
                return check_claim(project, self.store, payload, check_sources)
            return validation_action(
                project,
                self.store,
                offline_access,
                check_sources,
                possible_decisions,
                action,
                payload,
            )

        if action in beliefs.FIELDS or action in formation.FIELDS:

            def knowledge_authority():
                check(Operation.PREPARE_STUDY, VISIBILITY)
                return person

            return write_knowledge(
                project, self.store, knowledge_authority, commercial_index, today, action, payload
            )

        if action == "save-offer":
            check(Operation.IMPORT_EVIDENCE, VISIBILITY)
            payload = offer_file(payload, today)
            action = "upload"
        if action in {
            "plan-reader",
            "approve-reader",
            "close-reader",
            "plan-evidence",
            "approve-evidence",
            "close-evidence",
        }:
            operation, kind = action.split("-")
            service = self.checks if kind == "reader" else self.investigations
            return service.dispatch(
                project, offline_access, operation, payload, context=actor.context
            )

        if action in {"plan", "product", "review", "traffic"}:
            check(Operation.PREPARE_STUDY if action == "plan" else Operation.IMPORT_EVIDENCE)
            return run(action, payload)
        if action in {
            "settings",
            "upload",
            "observe",
            "message",
            "save-plan",
            "rename",
            "acknowledge-source",
        }:

            def guard(permission, pinned_method=None):
                if action == "settings":
                    check(Operation.MANAGE_PROJECT_SETTINGS)
                elif permission == "import":
                    check(Operation.IMPORT_EVIDENCE, VISIBILITY)
                else:
                    current = check(
                        Operation.PREPARE_STUDY,
                        VISIBILITY if action == "acknowledge-source" else None,
                    )
                    if pinned_method is not None:
                        authorise_study(
                            project,
                            current.scope,
                            INSTALLED,
                            pinned_method,
                            Operation.PREPARE_STUDY,
                        )
                return person

            def decide(query, method):
                check(Operation.PREPARE_STUDY)
                return route(query, method, options, RULES, Policy())

            return change(
                project,
                self.store,
                guard,
                run,
                decide,
                action,
                payload,
                monitor=SourceMonitor(today) if VISIBILITY in enabled else None,
                form=form_knowledge,
                index=commercial_index,
            )
        raise PermissionError("Operation unavailable")


def hosted_dispatch(
    *, identity: CurrentIdentity, access: AssignedAccess, store: "WorkspaceStore"
) -> HostedDispatch:
    """The server supplies request-local, verified dependencies explicitly."""
    return HostedDispatch(identity=identity, access=access, store=store)


def local_dispatch(
    root,
    identity=None,
    *,
    model=None,
    demo=False,
    owner=None,
    search_key=None,
    free_search_only=False,
    skill_source=None,
    platform_access=None,
    challenger=None,
    port=8765,
):
    """Compose project folders only for the local pilot. Scope is explicit on every request."""
    from functools import lru_cache
    from threading import RLock

    from .commerce.adapters.probes import probe_reader
    from .commerce.adapters.shopify import read_public_variant
    from .commerce.application.acquisition import collect_variant
    from .commerce.application.probes import run_probe
    from .commerce.domain.acquisition import propose
    from .commerce.domain.formation import review as form_knowledge
    from .commerce.domain.ontology import commercial_index, offer_file
    from .commerce.domain.probes import plan_probe
    from .commerce.domain.quality import check_citation
    from .commerce.domain.routing import EVIDENCE_CHECKS
    from .commerce.domain.routing import RULES as routing_rules
    from .commerce.domain.source_change import SourceMonitor
    from .commerce.domain.validation import possible_decisions, record, validate
    from .commerce.domain.vocabulary import RELATED
    from .commerce.ports import Methods
    from .evaluation.application import platform
    from .evaluation.domain import RUNS, catalogue
    from .harness.adapters.connections import Connections
    from .harness.adapters.live import LABEL, MODEL, probe_key
    from .harness.adapters.ollama import Ollama
    from .harness.adapters.sqlite import SQLiteIndex
    from .harness.application import investigate, suggest
    from .harness.domain import Document, Policy, route
    from .plugins.ai_visibility.domain import mentioned
    from .projects.adapters.directory import Directory
    from .projects.application import (
        ACTIONS,
        MEMORY_FIELDS,
        Acquisitions,
        ResearchProbes,
        change,
        check_claim,
        create,
        knowledge_view,
        preview,
        project_snapshot,
        review_evidence,
        review_match,
        validation_action,
        write_knowledge,
    )
    from .projects.domain import beliefs, formation, key, lab
    from .workspace.domain import available_plugins, require_scope

    policy = Policy()
    reader = model or Ollama()
    connections = Connections(port, demo=demo, owner=owner)
    tenant = "local"
    store = Directory(root)

    def collect(report, plan):
        return collect_variant(report, plan, read_public_variant)

    acquisitions = Acquisitions(store, propose, None if demo else collect)
    configured = {"openai": connections.owner, "serpapi": None if demo else search_key}

    def propose_probe(fields):
        plan = plan_probe(fields, openai_model=MODEL)
        plan["funding"] = "personal" if configured[plan["provider"]] else "own_key"
        if free_search_only and plan["provider"] == "serpapi" and configured["serpapi"]:
            plan["free_only"] = True
        return plan

    def bind_probe(plan, credentials):
        provider = plan["provider"]
        reader = probe_reader(probe_key(provider, configured[provider], credentials))
        return lambda check: run_probe(plan, reader, Methods(mentioned, None, None), check)

    probes = ResearchProbes(store, propose_probe, bind_probe, form_knowledge)

    current_skill = passage_skill if demo or skill_source is None else skill_source

    checks, investigations = _project_readers(store, current_skill, configured)
    # A service and its required method are registered together. No default grant.
    collection_services = {
        "acquisition": (FIT, acquisitions),
        "probe": (VISIBILITY, probes),
        "reader": (VISIBILITY, checks),
        "evidence": (VISIBILITY, investigations),
    }
    projects = set(store.list_projects(tenant))
    home = Project(tenant, "Commerce")
    if home not in projects:
        create(store, home, "Commerce", "")
        projects.add(home)
    # Standalone threads have their own scope, never a selected client project.
    inbox = Project(tenant, "local-analyst")
    personal = Directory(root / "standalone")
    if inbox not in personal.list_projects(tenant):
        create(personal, inbox, "Outside projects", "")
    enabled = frozenset(p.plugin_id for p in INSTALLED)
    access = MemoryProjectAccess(
        people={("local", "preview"): "local-analyst"},
        memberships=[Membership(tenant, "local-analyst", Role.ANALYST)],
        projects=projects | {inbox},
        entitlements={tenant: enabled},
        settings={p: enabled for p in projects | {inbox}},
    )
    analyst = VerifiedIdentity("local", "preview", datetime.now(UTC) + timedelta(hours=8))
    current = identity or (lambda: analyst)
    registry = RLock()

    def authorize(p, operation):
        actor = require_identity(current, p)
        return require_scope(p, access.resolve(actor.issuer, actor.subject, p), operation)

    def release():
        skill = current_skill()
        return {
            "name": skill.name,
            "version": skill.version,
            "digest": skill.digest,
            "packaged": passage_skill().digest == skill.digest,
        }

    def route_project(path, payload, *, credentials=None):
        if credentials and not path.endswith(
            ("/live", "/approve-probe", "/approve-reader", "/approve-evidence")
        ):
            raise PermissionError
        if path.startswith("/api/connect/"):
            authorize(home, Operation.PREPARE_STUDY)
            return connections.connect(path.removeprefix("/api/connect/"), payload)
        if path in {"/api/projects", "/api/new-project"}:
            with registry:
                authorize(home, Operation.VIEW_REPORT)
                if path == "/api/new-project":
                    authorize(home, Operation.PREPARE_STUDY)
                    if not isinstance(payload, dict) or set(payload) != {"name", "instructions"}:
                        raise ValueError("Expected a project name and instructions")
                    p = Project(tenant, key())
                    create(store, p, payload["name"], payload["instructions"])
                    access.settings[p] = enabled
                    access.projects.add(p)
                    projects.add(p)
                    return store.summary(p)
                summaries = []
                for p in projects:
                    authorize(p, Operation.VIEW_REPORT)
                    summaries.append(store.summary(p))
                return sorted(summaries, key=lambda x: x["updated"], reverse=True)
        parts = path.split("/")
        standalone = len(parts) == 4 and parts[:3] == ["", "api", "chats"]
        action = parts[-1]
        if standalone:
            p = inbox
            if action in {
                "settings",
                "settings-history",
                "download",
                "upload",
                "acknowledge-source",
                "save-offer",
                "lab-history",
                "suggest",
                "review-match",
                "validate",
                *MEMORY_FIELDS,
                *beliefs.FIELDS,
                *formation.FIELDS,
            } or (
                isinstance(payload, dict)
                and (payload.get("basis") is not None or payload.get("file") is not None)
            ):
                raise PermissionError("Standalone chat has no project sources")
        elif len(parts) == 5 and parts[:3] == ["", "api", "p"]:
            p = Project(tenant, parts[3])
            if p not in projects:
                raise PermissionError("Select a project")
        else:
            raise PermissionError("Select a project")
        records = personal if standalone else store
        live = action == "live"
        if live:
            action = "investigate"
        authorize(p, Operation.VIEW_REPORT)
        service = commerce_dispatch(current, access, p)

        def run(method, data):
            return service("/api/" + method, data)

        def execute(method, data):
            # Model inputs originate only from the validated planner in change().
            if method == "investigator":
                authorize(p, Operation.VIEW_EVIDENCE)
                selected = (
                    connections.resolve(*(credentials or (None, None, None))) if live else reader
                )
                result = investigate(selected, data, EVIDENCE_CHECKS)
                if live:
                    result["provider"] = selected.provider
                return result
            return run(method, data)

        def guard(permission, pinned_method=None):
            scope = authorize(
                p, Operation.PREPARE_STUDY if permission == "prepare" else Operation.IMPORT_EVIDENCE
            )

            if pinned_method is not None:
                authorise_study(p, scope, INSTALLED, pinned_method, Operation.PREPARE_STUDY)
            if (
                action in ("upload", "acknowledge-source", "observe")
                and monitor is not None
                and VISIBILITY not in available_plugins(INSTALLED, scope)
            ):
                raise PermissionError
            return scope.membership.person_id

        def decide(query, method):
            scope = authorize(p, Operation.PREPARE_STUDY)
            options = {m.plugin_id: m.name for m in available_plugins(INSTALLED, scope)}
            return route(query, method, options, routing_rules, policy)

        if action in {
            "plan-acquisition",
            "approve-acquisition",
            "close-acquisition",
            "plan-probe",
            "approve-probe",
            "close-probe",
            "resolve-probe",
            "cite-probe",
            "plan-evidence",
            "approve-evidence",
            "close-evidence",
            "plan-reader",
            "approve-reader",
            "close-reader",
        }:
            operation, kind = action.split("-")
            plugin, service_reads = collection_services[kind]
            if standalone:
                raise PermissionError

            def authorize_collection():
                scope = authorize(p, Operation.IMPORT_EVIDENCE)
                if plugin not in available_plugins(INSTALLED, scope) or not all(
                    scope.membership.allows(op)
                    for op in (Operation.VIEW_EVIDENCE, Operation.PREPARE_STUDY)
                ):
                    raise PermissionError
                return scope.membership.person_id

            if operation in {"resolve", "cite"}:
                return review_evidence(
                    p,
                    store,
                    authorize_collection,
                    operation,
                    payload,
                    lambda capture, files, fields: check_citation(
                        capture, files, fields, datetime.now(UTC).date()
                    ),
                )
            return service_reads.dispatch(p, authorize_collection, operation, payload, credentials)
        if action in {"suggest", "review-match", "validate", *MEMORY_FIELDS}:

            def authorize_review():
                scope = authorize(p, Operation.VIEW_EVIDENCE)
                prepared = authorize(p, Operation.PREPARE_STUDY)
                if scope.membership != prepared.membership:
                    raise PermissionError
                return scope.membership.person_id

            today = datetime.now(UTC).date()
            parse = lru_cache(maxsize=64)(record)

            def check(claim, count, docs):
                return validate(claim, count, docs, today, parse=parse)

            if action in MEMORY_FIELDS:
                return validation_action(
                    p, store, authorize_review, check, possible_decisions, action, payload
                )
            authorize_review()
            if action == "validate":
                result = check_claim(p, store, payload, check)
                authorize_review()
                return result

            def search(rows, query):
                return suggest(
                    p,
                    SQLiteIndex(p, store.folder(p)),
                    [Document(*row) for row in rows],
                    query,
                    policy,
                    related=RELATED,
                )

            if action == "review-match":
                return review_match(p, store, authorize_review, payload, decide, search)
            result = preview(store.read(p), payload, decide, search)
            authorize_review()
            return result

        def permissions():
            actor = require_identity(current, p)
            scope = require_scope(
                p, access.resolve(actor.issuer, actor.subject, p), Operation.VIEW_EVIDENCE
            )
            allowed = scope.membership.allows
            # An injected identity never inherits the local developer's operator grant.
            operator = not demo and (
                identity is None if platform_access is None else platform_access(actor) is True
            )
            enabled = available_plugins(INSTALLED, scope)
            return catalogue(
                operator,
                not standalone,
                allowed(Operation.REQUEST_OFFLINE_RUN) and VISIBILITY in enabled and FIT in enabled,
                allowed(Operation.PREPARE_STUDY) and VISIBILITY in enabled,
                allowed(Operation.IMPORT_EVIDENCE),
            )

        if action == "catalogue":
            if payload != {}:
                raise ValueError("Scope is determined by the workspace.")
            return permissions()

        monitor = SourceMonitor(datetime.now(UTC).date())
        if action == "save-offer":
            action = "upload"
            guard("import")
            payload = offer_file(payload, monitor.today)
        if action in beliefs.FIELDS or action in formation.FIELDS:

            def knowledge_authority():
                scope = authorize(p, Operation.PREPARE_STUDY)
                if VISIBILITY not in available_plugins(INSTALLED, scope):
                    raise PermissionError
                return scope.membership.person_id

            return write_knowledge(
                p, records, knowledge_authority, commercial_index, monitor.today, action, payload
            )
        if action == "lab-history":
            scope = authorize(p, Operation.VIEW_EVIDENCE)
            state = records.read(p)
            if payload != {"revision": state["revision"]}:
                raise ValueError("Project changed. Reload to see its latest activity.")
            result = {
                "revision": state["revision"],
                "events": lab.history(state),
                **lab.inbox(state, monitor.eligible(state["files"])),
                "current": list(lab.current_cases(state)),
                "knowledge": knowledge_view(p, state, commercial_index, monitor.today),
            }
            if scope != authorize(p, Operation.VIEW_EVIDENCE):
                raise PermissionError
            return result

        if action == "memory" and (
            not isinstance(payload, dict)
            or set(payload) != {"mode"}
            or payload["mode"] not in ("rules", "model", "gepa")
        ):
            raise ValueError("Only a synthetic study mode is accepted")
        if action in ("lab-recording", "lab-release") or any(
            action in ops for ops in RUNS.values()
        ):

            def execute_study(method, data):
                if method == "memory":
                    return memory_experiment(data["mode"], reader)
                return run(method, data)

            def recording(study):
                return study_recording(study, challenger=challenger)

            return platform(action, payload, permissions, recording, release, execute_study)
        if action in {"open", "settings-history", "upgrade-project", "download", "export"}:

            def snapshot_authority():
                scope = authorize(p, Operation.VIEW_EVIDENCE)
                if action != "open" and not scope.membership.allows(Operation.PREPARE_STUDY):
                    raise PermissionError
                if action == "upgrade-project" and not scope.membership.allows(
                    Operation.IMPORT_EVIDENCE
                ):
                    raise PermissionError
                return scope.membership.person_id

            result = project_snapshot(p, records, snapshot_authority, action, payload)
            if action in {"open", "upgrade-project"} and "state" in result:
                info = run("start", {})
                info["connection"] = {
                    "demo": demo,
                    "personal": bool(connections.owner),
                    "label": LABEL,
                }
                if standalone:
                    info.pop("case")
                result["workspace"] = info
            return result
        if action in ACTIONS:
            if action in ("upload", "acknowledge-source", "observe"):
                scope = authorize(p, Operation.VIEW_EVIDENCE)
                if VISIBILITY not in available_plugins(INSTALLED, scope):
                    monitor = None
            return change(
                p,
                records,
                guard,
                execute,
                decide,
                action,
                payload,
                monitor=monitor,
                form=None if standalone or monitor is None else form_knowledge,
                index=commercial_index,
            )
        return run(action, payload)

    def dispatch(path, payload, *, credentials=None):
        result = route_project(path, payload, credentials=credentials)
        return _project_projection(result)

    return dispatch


def _project_projection(result):
    from .commerce.domain.quality import inspect, snapshots
    from .governance.domain import LIMITS
    from .projects.domain.reader import comparisons

    # Project current source eligibility at read time, outside immutable evidence.
    if isinstance(result, dict) and isinstance(result.get("state"), dict):
        state = result["state"]
        index = snapshots(state["files"], datetime.now(UTC).date())
        state["quality"] = {
            item["id"]: inspect(item["data"]["capture"], index)
            for item in state["artefacts"]
            if item["kind"] == "investigation"
        }
        state["reader_comparisons"] = comparisons(state)
        state["reader_limits"] = {metric: LIMITS[metric] for metric in ("mean_tokens", "p95_ms")}
    return result


def local_workspace(*, demo=False, challenger=None):
    from pathlib import Path

    from .commerce.adapters.http import serve
    from .harness.adapters.live import development_key, serpapi_free_only, serpapi_key

    repo = Path(__file__).resolve().parents[1]
    port = 8767 if demo else 8765
    root = repo / ".local" / ("demo-projects" if demo else "projects")
    owner = None if demo else development_key(repo / ".env.local")
    search_key = None if demo else serpapi_key(repo / ".env.local")
    free_only = bool(search_key) and serpapi_free_only(repo / ".env.local")
    serve(
        local_dispatch(
            root,
            demo=demo,
            owner=owner,
            search_key=search_key,
            free_search_only=free_only,
            skill_source=active_passage_skill,
            challenger=challenger,
            port=port,
        ),
        port,
    )


def memory_experiment(mode="rules", model=None, *, transfer=None):
    from pathlib import Path
    from tempfile import TemporaryDirectory

    from .harness.adapters.gepa import optimise
    from .harness.adapters.ollama import Ollama
    from .harness.adapters.sqlite import SQLiteIndex
    from .harness.application import memory_trial

    if mode not in ("rules", "model", "gepa"):
        raise ValueError("Choose a memory experiment")
    project = Project("synthetic", "memory")
    with TemporaryDirectory() as root:
        return memory_trial(
            SQLiteIndex(project, Path(root)),
            project,
            (model or Ollama()) if mode != "rules" else None,
            optimise if mode == "gepa" else None,
            transfer=transfer,
        )


def openai_memory_experiment(organization: str):
    """Explicit personal CLI only. The local and demo HTTP modes cannot select this."""
    from pathlib import Path

    from .harness.adapters.live import LiveModel, development_key

    key = development_key(Path(__file__).resolve().parents[1] / ".env.local")
    if not key:
        raise ValueError("No private OpenAI configuration available.")
    model = LiveModel("openai", key, organization=organization)
    report = memory_experiment("gepa", model)
    report["usage"] = model.usage
    report["served_models"] = sorted(model.served_models)
    return report


def passage_protocol():
    from .commerce.application.validator import TOOL
    from .commerce.domain.validator import POLICY
    from .harness.adapters.live import MODEL

    skill = passage_skill()
    return {
        "name": skill.name,
        "version": skill.version,
        "digest": skill.digest,
        "tool": TOOL,
        "policy": POLICY,
        "model": MODEL,
    }


def _study_meter(model, binding):
    from time import monotonic

    interrupted = False

    def measured(call):
        nonlocal interrupted
        if interrupted:
            raise RuntimeError("Interrupted provider call. No retry.")
        interrupted = True
        before = model.usage.copy()
        start = monotonic()
        value = call()
        delta = {key: n - before[key] for key, n in model.usage.items()}
        if (
            delta.pop("requests", None) != 1
            or model.last_served_model != binding["model"]
            or any(
                type(delta.get(k)) is not int or delta[k] <= 0
                for k in ("input_tokens", "output_tokens")
            )
        ):
            raise RuntimeError("Missing response, invalid usage or unexpected served model.")
        interrupted = False
        return value, {**delta, "ms": round((monotonic() - start) * 1000)}

    return measured


def run_passage_study(model, record, *, optimise=None):
    from .commerce.application.validator import model_reader
    from .commerce.domain.reader_study import MANUAL, cases
    from .governance.application import compare
    from .harness.adapters.gepa import optimise as gepa
    from .harness.adapters.gepa import require_gepa
    from .harness.application import structured

    if optimise is None:
        require_gepa()
    binding = passage_protocol()

    measured = _study_meter(model, binding)

    def read(text, evidence):
        return measured(lambda: model_reader(model, text)(evidence))

    def reflect(prompt):
        return measured(
            lambda: structured(
                model,
                "Propose one concise additional rule for independently checking a product claim. "
                "Address the training errors without changing the output format or using outside knowledge. "
                "No product names or examples. Up to 60 words. Return JSON with key instruction.",
                {"training": prompt},
                ("instruction",),
                tokens=180,
                limit=500,
            )["instruction"]
        )

    return compare(
        baseline=passage_skill().instructions,
        manual=MANUAL,
        cases=cases(),
        binding=binding,
        read=read,
        reflect=reflect,
        optimise=optimise or gepa,
        record=record,
    )


def passage_ledger():
    from pathlib import Path

    return Path(__file__).resolve().parents[1] / ".local" / "passage-study-v1.sqlite"


def passage_release(action, *, study_id=None, reviewer=None, reason=None, path=None):
    from .commerce.domain.reader_study import cases, published_material
    from .commerce.domain.validator import judge
    from .governance.adapters.ledger import transact_review
    from .governance.application import review

    def exposed():
        yield from published_material()
        for case in challenge_cases() + merchant_repeats():
            yield case["input"]["claim"]
            yield case["input"]["passage"]

    def decide(events, command):
        return review(
            events,
            cases(),
            passage_protocol(),
            judge,
            published=exposed(),
            action=command,
            study_id=study_id,
            reviewer=reviewer,
            reason=reason,
        )

    return transact_review(path or passage_ledger(), decide, action)


def active_passage_skill(path=None):
    from .harness.adapters.skills import Skill

    path = path or passage_ledger()
    base = passage_skill()
    if not path.exists():
        return base
    status = passage_release("status", path=path)
    if status["state"] != "active":
        return base
    return Skill(base.name, status["active_version"], status["instructions"])


def _verified_passage_study():
    """Verify the same snapshot we deliver, including the identity of the published run."""
    from .commerce.domain.reader_study import cases
    from .commerce.domain.validator import judge
    from .evaluation.adapters.archive import published_study_id, read_recording
    from .governance.application import replay_published

    try:
        run = read_recording("skills")["study"]
        summary = replay_published(
            run, cases(), passage_protocol(), judge, study_id=published_study_id("skills")
        )
    except (
        KeyError,
        TypeError,
        ValueError,
        AttributeError,
        OSError,
        OverflowError,
        RecursionError,
    ) as exc:
        raise ValueError(
            "Skill comparison unavailable. The recording could not be verified."
        ) from exc
    return run, summary


def replay_passage_study():
    _, summary = _verified_passage_study()
    return summary


def live_passage_study(organization):
    from pathlib import Path

    from .commerce.domain.reader_study import cases
    from .commerce.domain.validator import judge
    from .governance.adapters.ledger import journal
    from .governance.application import replay
    from .harness.adapters.live import LiveModel, development_key

    repo = Path(__file__).resolve().parents[1]
    key = development_key(repo / ".env.local")
    if not key or not organization:
        raise ValueError("Provide a private OpenAI configuration and organisation.")
    model = LiveModel("openai", key, organization=organization)
    record = journal(passage_ledger())
    report = run_passage_study(model, record)
    replay(report, cases(), passage_protocol(), judge)
    record("evaluated", report)
    return report


def challenge_cases():
    import json
    from pathlib import Path

    from .commerce.domain.challenges import expand

    root = Path(__file__).resolve().parents[1] / "web/src"
    return expand(
        json.loads((root / "reader-challenges.json").read_text(encoding="utf-8")),
        json.loads((root / "merchant-cases.json").read_text(encoding="utf-8")),
    )


def merchant_repeats():
    import json
    from pathlib import Path

    from .commerce.domain.repeatability import schedule

    path = Path(__file__).resolve().parents[1] / "web/src/merchant-repeats.json"
    rows = json.loads(path.read_text(encoding="utf-8"))
    schedule(rows)
    return rows


def live_challenges(organization, *, repeat=False):
    from pathlib import Path

    from .commerce.application.challenges import run, run_repeats
    from .commerce.application.validator import model_reader
    from .governance.adapters.ledger import journal
    from .harness.adapters.live import LiveModel, development_key

    rows = merchant_repeats() if repeat else challenge_cases()
    execute = run_repeats if repeat else run
    ledger = "merchant-repeats-v1.sqlite" if repeat else "reader-challenges-v1.sqlite"
    repo = Path(__file__).resolve().parents[1]
    key = development_key(repo / ".env.local")
    if not key or not organization:
        raise ValueError("Provide a private OpenAI configuration and organisation.")
    model = LiveModel("openai", key, organization=organization)
    binding = passage_protocol()
    measure = _study_meter(model, binding)
    reader = model_reader(model, passage_skill().instructions)
    return execute(
        rows,
        binding,
        lambda evidence: measure(lambda: reader(evidence)),
        journal(repo / ".local" / ledger),
    )


def challenge_report(command, packets=None):
    import json

    from .commerce.domain.challenges import compare_reviews, review_packet

    rows = challenge_cases()
    if command == "blind":
        return review_packet(rows)
    if command == "form":
        return _review_form(review_packet(rows))
    if command == "compare":
        return compare_reviews(rows, *(json.loads(p.read_text(encoding="utf-8")) for p in packets))
    if command != "replay":
        raise ValueError("Unknown challenge operation.")
    summary = _verified_recording(rows, repeat=False)["analysis"]
    return {k: summary[k] for k in ("total", "by_kind")}


def _review_form(packet):
    import json
    from pathlib import Path

    template = Path(__file__).resolve().parents[1] / "web/challenge-review.html"
    encoded = json.dumps(packet).replace("<", "\\u003c")
    return template.read_text(encoding="utf-8").replace("__BLIND_PANEL__", encoded)


def merchant_report(command):
    from .commerce.domain.challenges import review_packet

    if command == "form":
        return _review_form(review_packet(merchant_repeats()))
    if command == "replay":
        return _verified_recording(merchant_repeats(), repeat=True)["analysis"]["total"]
    raise ValueError("Unknown merchant study operation.")


def _verified_recording(rows, *, repeat):
    import json
    from pathlib import Path

    from .commerce.application.challenges import replay, replay_repeats

    filename = "merchant-repeat-run.json" if repeat else "reader-challenge-run.json"
    path = Path(__file__).resolve().parents[1] / "web/src" / filename
    saved = json.loads(path.read_text(encoding="utf-8"))
    verify = replay_repeats if repeat else replay
    if saved["analysis"] != verify(rows, saved["report"], passage_protocol()):
        raise ValueError("Scores differ from recorded decisions.")
    return saved


def adjudication_report(paths):
    import json

    from .commerce.domain.adjudication import adjudicate, adjudication_packet, score
    from .commerce.domain.challenges import CORPUS, fingerprint

    packets = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    repeat = packets[0]["corpus"] != CORPUS
    rows = merchant_repeats() if repeat else challenge_cases()
    if len(packets) == 2:
        return _review_form(adjudication_packet(rows, *packets))
    decision = adjudicate(rows, *packets)
    report = _verified_recording(rows, repeat=repeat)["report"]
    return {
        **decision,
        "recording": fingerprint(report),
        "comparison": score(decision, report["rows"]),
    }


def completeness_report():
    from .commerce.application.completeness import evaluate

    rows = merchant_repeats()
    saved = _verified_recording(rows, repeat=True)
    return evaluate(rows, saved["report"])


def _hybrid_panel():
    import json
    from pathlib import Path

    from .commerce.domain.hybrid_study import panel

    root = Path(__file__).resolve().parents[1] / "web/src"
    return panel(
        *(
            json.loads((root / f"{name}.json").read_text(encoding="utf-8"))
            for name in ("claim-holdout", "claim-contrasts")
        )
    )


def hybrid_inputs():
    from importlib.resources import files

    from .harness.adapters.skills import packaged_skill

    skill = packaged_skill(files("assurance_lab.commerce").joinpath("skills", "compare-claim"))
    return _hybrid_panel(), skill


def live_hybrid(organization, *, study_model=None):
    from pathlib import Path

    from .commerce.application.hybrid import binding, run
    from .governance.adapters.ledger import journal
    from .governance.domain import digest, substitution_axis
    from .harness.adapters.live import LiveModel, development_key

    rows, skill = hybrid_inputs()
    repo = Path(__file__).resolve().parents[1]
    key = development_key(repo / ".env.local")
    if not key or not organization:
        raise ValueError("Provide a private OpenAI configuration and organisation.")
    model = LiveModel("openai", key, organization=organization, study_model=study_model)
    ledger = "claim-hybrid-v1.sqlite"
    if study_model is not None:
        original = _reference_hybrid()
        proposed = binding(model.name, skill)
        substitution_axis(original["binding"], proposed)
        ledger = f"claim-substitution-{digest(proposed)}.sqlite"
    return run(
        rows,
        model,
        skill,
        _study_meter(model, {"model": model.name}),
        journal(repo / ".local" / ledger),
    )


def study_recording(study, *, challenger=None):
    from .evaluation.adapters.archive import read_recording

    if study == "skills":
        import json

        run, summary = _verified_passage_study()
        # Send one snapshot for display and download. JS would re-encode 1.0 as 1,
        # which changes the identity of the published report.
        return {
            "studyJson": json.dumps(run, indent=2, allow_nan=False),
            "studyId": summary["study_id"],
        }
    if study == "cost":
        return {"study": cost_report()}
    if study == "adaptive":
        from .commerce.application.adaptive import replay as replay_adaptive

        return {
            "study": replay_adaptive(
                **read_recording("adaptive"), **read_recording("adaptive-reads")
            )
        }
    if study == "failures":
        from .commerce.application.failures import replay as replay_failures

        return {
            "study": replay_failures(
                **read_recording("failures"), **read_recording("failure-reads")
            )
        }
    if study == "falsification":
        from .commerce.application.falsification import replay as replay_falsification

        return {
            "study": replay_falsification(
                **falsification_inputs(), **read_recording("falsification-reads")
            )
        }
    if study == "generalisation":
        from .commerce.application.generalisation import replay as replay_patterns

        return {
            "study": replay_patterns(
                generalisation_inputs(),
                coffee_inputs(),
                **read_recording("pattern-reads"),
                **read_recording("coffee-reads"),
                **read_recording("pattern-assessments"),
                merchant_cases=study_recording("transfer")["study"]["cases"],
                handoffs=formation_report(),
            )
        }
    if study == "formation":
        return {"study": formation_report()}
    if study == "lessons":
        from .commerce.application.lessons import replay as replay_lessons

        return {"study": replay_lessons(**lesson_inputs(), **read_recording("lessons"))}
    if study == "authority":
        from .commerce.application.authority import cross_checks
        from .commerce.application.authority import replay as replay_authority
        from .governance.domain import lesson_memory

        result = replay_authority(
            study_recording("discovery")["study"],
            **read_recording("authority-pilot"),
            **read_recording("authority"),
        )
        checks = cross_checks(**read_recording("authority-checks"))
        memory = lesson_memory(result.pop("revisions"), checks)
        if any(c["version"] != memory["versions"][-1]["id"] for c in checks):
            raise ValueError("Cross-checks refer to another lesson")
        return {"study": dict(result, checks=checks, memory=memory)}
    if study == "discovery":
        from .commerce.application.discovery import replay as replay_discovery

        return {
            "study": replay_discovery(
                **read_recording("discovery"), **read_recording("discovery-reads")
            )
        }
    if study == "calibration":
        from .commerce.application.calibration import replay as replay_calibration

        merchant_cases = study_recording("transfer")["study"]["cases"]
        return {
            "study": replay_calibration(
                **read_recording("calibration"),
                **read_recording("calibration-reads"),
                merchant_cases=merchant_cases,
            )
        }
    if study == "transfer":
        from .commerce.application.merchant_transfer import replay
        from .governance.application import repeated_comparison

        study_data, profiles = replay(
            **read_recording("transfer"), **read_recording("transfer-reads")
        )
        return {"study": {**study_data, **repeated_comparison(profiles)}}
    if study == "substitutions":
        study_data = substitution_report(challenger)
        changed = {
            case["id"]
            for comparison in study_data["comparisons"]
            for case in comparison["fixed"] + comparison["regressions"]
        }
        study_data["examples"] = {
            row["id"]: row["input"] for row in _hybrid_panel() if row["id"] in changed
        }
        return {"study": study_data}
    data = read_recording(study)
    if study == "sources":
        data["hybrid"] = verify_hybrid(data["hybrid"])
    return data


def verify_hybrid(report):
    from .commerce.application.hybrid import replay
    from .commerce.domain.challenges import fingerprint
    from .commerce.domain.hybrid_study import RECORDING

    # Preserve the historical model and skill binding when the active defaults change.
    if fingerprint(report) != RECORDING:
        raise ValueError("The published claim study has changed.")
    return {"report": report, "analysis": replay(_hybrid_panel(), report, report["binding"])}


def _reference_hybrid():
    from .evaluation.adapters.archive import read_recording

    return verify_hybrid(read_recording("sources")["hybrid"])["report"]


def substitution_report(candidate=None):
    from functools import partial

    from .commerce.application.hybrid import profiles
    from .governance.application import substitutions

    return substitutions(_reference_hybrid(), candidate, partial(profiles, _hybrid_panel()))


def live_discovery(organization):
    from .commerce.application.discovery import MODEL, run

    return _live_diagnostic(organization, MODEL, run, "discovery", "discovery-v1.sqlite")


def live_calibration(organization):
    from .commerce.application.calibration import MODEL, run

    return _live_diagnostic(organization, MODEL, run, "calibration", "calibration-v1.sqlite")


def live_transfer(organization):
    from .commerce.application.merchant_transfer import MODEL, run

    return _live_diagnostic(organization, MODEL, run, "transfer", "merchant-transfer-v1.sqlite")


def _live_diagnostic(organization, model_id, run, study, ledger, *, inputs=None):
    from pathlib import Path

    from .evaluation.adapters.archive import read_recording
    from .governance.adapters.ledger import journal
    from .harness.adapters.live import LiveModel, development_key

    repo = Path(__file__).resolve().parents[1]
    key = development_key(repo / ".env.local")
    if not key or not organization:
        raise ValueError("Provide a private OpenAI configuration and organisation.")
    model = LiveModel("openai", key, organization=organization, study_model=model_id)
    return run(
        **(inputs if inputs is not None else read_recording(study)),
        model=model,
        measure=_study_meter(model, {"model": model_id}),
        record=journal(repo / ".local" / ledger),
    )


def live_authority(organization):
    from pathlib import Path

    from .commerce.adapters.authority import hosted_search
    from .commerce.application.authority import MODEL, run
    from .evaluation.adapters.archive import read_recording
    from .governance.adapters.ledger import journal
    from .harness.adapters.live import LiveModel, development_key, post

    repo = Path(__file__).resolve().parents[1]
    key = development_key(repo / ".env.local")
    if not key or not organization:
        raise ValueError("Provide a private OpenAI configuration and organisation.")
    model = LiveModel("openai", key, organization=organization, study_model=MODEL)
    return run(
        study_recording("discovery")["study"],
        read_recording("authority-pilot")["pilot"],
        model,
        hosted_search(post, key, organization, MODEL),
        _study_meter(model, {"model": MODEL}),
        journal(repo / ".local" / "authority-v1-1.sqlite"),
    )


def lesson_inputs():
    from importlib.resources import files

    from .evaluation.adapters.archive import read_recording
    from .harness.adapters.skills import packaged_skill

    directory = files("assurance_lab.commerce").joinpath("skills")
    return {
        **read_recording("lesson-panel"),
        "version": study_recording("authority")["study"]["memory"]["versions"][-1],
        "skill": packaged_skill(directory.joinpath("investigate-claim")),
        "review": packaged_skill(directory.joinpath("review-observations")),
    }


def live_lessons(organization):
    from .commerce.application.lessons import MODEL, run

    return _live_diagnostic(
        organization,
        MODEL,
        run,
        "lesson-panel",
        "lesson-transfer-v1.sqlite",
        inputs=lesson_inputs(),
    )


def formation_skill():
    from importlib.resources import files

    from .harness.adapters.skills import packaged_skill

    return packaged_skill(files("assurance_lab.commerce").joinpath("skills", "review-observations"))


def live_formation(organization):
    from .commerce.application.formation import MODEL, run

    return _live_diagnostic(
        organization,
        MODEL,
        run,
        "formation",
        "formation-v1.sqlite",
        inputs={"skill": formation_skill()},
    )


def formation_report():
    from .commerce.application.formation import replay
    from .evaluation.adapters.archive import read_recording

    return replay(formation_skill(), **read_recording("formation"))


def generalisation_inputs():
    from .evaluation.adapters.archive import read_recording

    return {
        **read_recording("discovery"),
        **read_recording("pattern-reviews"),
        "skill": formation_skill(),
    }


def live_generalisation(organization):
    from .commerce.application.generalisation import MODEL, run

    return _live_diagnostic(
        organization,
        MODEL,
        run,
        "generalisation",
        "pattern-transfer-v1.sqlite",
        inputs=generalisation_inputs(),
    )


def coffee_inputs():
    from .evaluation.adapters.archive import read_recording

    return {
        **read_recording("discovery"),
        **read_recording("coffee-reviews"),
        "cases": read_recording("merchant")["cases"],
        "skill": formation_skill(),
    }


def live_coffee_patterns(organization):
    from .commerce.application.generalisation import MODEL, run_coffee
    from .evaluation.adapters.archive import read_recording

    return _live_diagnostic(
        organization,
        MODEL,
        run_coffee,
        "generalisation",
        "coffee-patterns-v1.sqlite",
        inputs={**coffee_inputs(), **read_recording("pattern-reads")},
    )


def falsification_inputs():
    from .evaluation.adapters.archive import read_recording

    return {
        **read_recording("falsification"),
        "coffee": read_recording("coffee-reads")["report"],
        "hardware": read_recording("pattern-reads")["prior"],
    }


def live_falsification(organization):
    from .commerce.application.falsification import MODEL, run

    return _live_diagnostic(
        organization,
        MODEL,
        run,
        "falsification",
        "falsification-v1.sqlite",
        inputs=falsification_inputs(),
    )


def live_failures(organization):
    from .commerce.application.failures import MODEL, run

    return _live_diagnostic(organization, MODEL, run, "failures", "failure-comparison-v1.sqlite")


def live_adaptive(organization):
    from .commerce.application.adaptive import MODEL, run

    return _live_diagnostic(organization, MODEL, run, "adaptive", "adaptive-v1.sqlite")


def cost_report(**options):
    from .commerce.application.cost_study import replay
    from .evaluation.adapters.archive import read_recording

    return replay(**cost_inputs(), **read_recording("cost-reads"), **options)


def cost_inputs():
    from .commerce.adapters.cost_definition import published_cost_definition
    from .evaluation.adapters.archive import published_study_id, read_recording

    return {
        "definition": published_cost_definition(published_study_id("cost")),
        **read_recording("adaptive"),
        "control": read_recording("adaptive-reads")["report"],
        "searches": read_recording("authority")["report"],
    }


def live_cost_study(organization):
    from .commerce.application.cost_study import MODEL, run

    return _live_diagnostic(
        organization, MODEL, run, "cost", "cost-study-v1.sqlite", inputs=cost_inputs()
    )

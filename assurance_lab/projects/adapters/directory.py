"""One authoritative manifest per local project. Publish immutable content first."""

import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from threading import RLock
from uuid import uuid4

from assurance_lab.contracts import Project

from ..domain import find, now
from ..domain.history import (
    READ_LEDGERS,
    RECEIPT_RESERVE_BYTES,
    ContentError,
    LegacyProject,
    binding,
    check_capacity,
    current_settings,
    normalise,
    settings,
    snapshot_bytes,
)
from ..domain.observations import digest

LOCK = RLock()
SCHEMA = "local-project/v2"
BODIES = {"files": "text", "artefacts": "data"}


@contextmanager
def _writer(folder):
    # The manifest inode changes on every commit. Lock the stable directory instead.
    with LOCK:
        if os.name != "posix":
            yield
            return
        import fcntl

        fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)


def _safe(value):
    if not isinstance(value, str) or not re.fullmatch("[a-zA-Z0-9_-]{1,80}", value):
        raise PermissionError("Invalid project identifier")
    return value


def _json(data):
    return json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False).encode()


def _save(path, data, authorize=None):
    tmp = path.with_name(uuid4().hex + ".tmp")
    try:
        with tmp.open("xb") as f:
            os.chmod(tmp, 0o600)
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        if authorize is not None:
            authorize()
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def _publish(path, data, authorize):
    # An interrupted commit may have staged this exact object already.
    if path.is_symlink():
        raise ContentError("Invalid resource location.")
    created = not path.exists()
    if created:
        _save(path, data, authorize)
    if not path.is_file() or path.read_bytes() != data:
        raise ContentError("Existing project content cannot be replaced.")
    return created


def _decode(collection, raw):
    try:
        value = raw.decode()
        return normalise(value) if collection == "files" else json.loads(value)
    except ValueError as exc:
        raise ContentError("Unreadable project content. Restore the original bytes.") from exc


def _check_snapshot(index, bodies):
    """Count the complete next revision, including the original text of each upload."""
    snapshot = index.copy()
    for collection, field in BODIES.items():
        snapshot[collection] = [
            {**meta, field: body}
            for meta, body in zip(index[collection], bodies[collection], strict=True)
        ]
    check_capacity(snapshot)


class Directory:
    def __init__(self, root: Path):
        self.root = root.resolve()

    def folder(self, p):
        file = self.root / _safe(p.tenant_id) / _safe(p.project_id)
        if file.resolve() != file:
            raise PermissionError("Invalid project location")
        return file

    def list_projects(self, tenant):
        base = self.root / _safe(tenant)
        if not base.exists():
            return []
        return [
            Project(tenant, f.name)
            for f in sorted(base.iterdir())
            if not f.is_symlink() and (f / "project.json").is_file()
        ]

    def _manifest(self, p):
        index = self.folder(p) / "project.json"
        if index.is_symlink() or not index.is_file():
            raise PermissionError("Project unavailable")
        raw = index.read_bytes()
        state = json.loads(raw)
        if (state["tenant"], state["id"]) != (p.tenant_id, p.project_id):
            raise PermissionError("Invalid project scope")
        return state, raw

    def _index(self, p, *, allow_legacy=False):
        state, _ = self._manifest(p)
        if "schema" not in state:
            if (
                allow_legacy
                and "settings_history" not in state
                and "settings_revision" not in state
            ):
                return state
            raise LegacyProject("Unverified legacy project. Review before establishing a baseline.")
        if state["schema"] != SCHEMA:
            raise ContentError("Unsupported project manifest.")
        current = current_settings(state)
        state.update(name=current["name"], instructions=current["instructions"])
        return state

    def settings_history(self, project):
        index = self._index(project)
        return index["revision"], index["settings_history"]

    def summary(self, p):
        try:
            state = self._index(p, allow_legacy=True)
            if not isinstance(state["updated"], str) or not isinstance(state["name"], str):
                raise ContentError("Invalid project summary.")
            return {k: state[k] for k in ("id", "name", "updated")}
        except (ValueError, OSError, KeyError, TypeError, AttributeError, RecursionError):
            # The caller has authorised the project ID. Trust no fields from a damaged index.
            return {
                "id": p.project_id,
                "name": "Unavailable project",
                "updated": "",
                "unavailable": True,
            }

    def _path(self, p, collection, item):
        base = self.folder(p) / collection
        path = base / (_safe(item["id"]) + (".txt" if collection == "files" else ".json"))
        if base.is_symlink() or path.is_symlink():
            raise ContentError("Invalid resource location.")
        return path

    def _bytes(self, project, collection, item):
        path = self._path(project, collection, item)
        try:
            if path.is_file():
                if "content" in item:
                    pin = item["content"]
                    if not isinstance(pin, dict) or path.stat().st_size != pin.get("bytes"):
                        raise ContentError(
                            "Project content changed. Restore the original file or artefact."
                        )
                return path.read_bytes()
        except OSError as exc:
            raise ContentError("Unable to read project content.") from exc
        raise ContentError("Missing project content. Restore the original file or artefact.")

    def _verified(self, project, collection, item):
        raw = self._bytes(project, collection, item)
        pin = item.get("content")
        if not isinstance(pin, dict) or pin != binding(
            project, collection, item, raw, pin.get("project_revision"), pin.get("origin")
        ):
            raise ContentError("Project content changed. Restore the original file or artefact.")
        return raw

    def validation_history(self, project):
        state = self._index(project)
        return state.get("validation_cases", []), state.get("validation_notes", [])

    def file_snapshot(self, project):
        """Check the pinned bytes at iteration time, after the caller checks its budget."""
        state = self._index(project)
        files = state["files"]
        return (
            state["revision"],
            len(files),
            (
                {**item, "text": _decode("files", self._verified(project, "files", item))}
                for item in files
            ),
        )

    def read(self, project):
        state = self._index(project)
        # Historical instructions have a separate permission boundary.
        del state["settings_history"]
        for collection, field in BODIES.items():
            for item in state[collection]:
                item[field] = _decode(collection, self._verified(project, collection, item))
        return state

    def download(self, project, revision, identity):
        state = self._index(project)
        if revision != state["revision"]:
            raise ValueError("Project changed. Reload before downloading.")
        item = find(state["files"], identity)
        raw = self._verified(project, "files", item)
        return {**item, "text": raw.decode()}

    def _legacy(self, project):
        state, original = self._manifest(project)
        if any(k in state for k in ("schema", "settings_revision", "settings_history")):
            raise ValueError("Only an unversioned project can be upgraded.")
        bodies = {collection: [] for collection in BODIES}
        for collection in BODIES:
            for item in state[collection]:
                if "content" in item:
                    raise ContentError("Partially versioned project. Restore its manifest.")
                raw = self._bytes(project, collection, item)
                data = _decode(collection, raw)
                bodies[collection].append(raw.decode() if collection == "files" else data)
                item["content"] = binding(
                    project, collection, item, raw, state["revision"] + 1, "legacy"
                )
        preview = {
            "status": "unverified",
            "name": state["name"],
            "revision": state["revision"],
            **{collection: len(items) for collection, items in bodies.items()},
            "baseline": digest(state),
        }
        return state, original, preview, bodies

    def legacy_preview(self, project):
        return self._legacy(project)[2]

    def upgrade(self, project, baseline, authorize):
        with _writer(self.folder(project)):
            index, original, preview, bodies = self._legacy(project)
            if baseline != preview["baseline"]:
                raise ValueError("Legacy project changed. Review it again before upgrading.")
            folder = self.folder(project)
            index.update(schema=SCHEMA, revision=index["revision"] + 1, updated=now())
            index["legacy_baseline"] = index["settings_revision"] = index["revision"]
            index["settings_history"] = [settings(index, origin="legacy")]
            _check_snapshot(index, bodies)
            authorize()
            _publish(folder / "project.legacy.json", original, authorize)
            self._write(project, index, authorize)

    def _write(self, project, index, authorize=None):
        manifest = {k: v for k, v in index.items() if k not in ("name", "instructions")}
        _save(self.folder(project) / "project.json", _json(manifest), authorize)

    def discard_pending_read(self, project, ledger, reservation, usage, elapsed_ms):
        """Close only this reservation without loading inaccessible or damaged bodies."""
        if ledger not in READ_LEDGERS:
            raise PermissionError
        counters = ("requests", "input_tokens", "output_tokens")
        if ledger == "probes":
            counters += (
                "account_checks",
                "web_search_calls",
                "completed_search_events",
                "unresolved_search_events",
            )
        with _writer(self.folder(project)):
            index = self._index(project)
            row = find(index.get(ledger, []), reservation["id"])
            if row["status"] != "pending" or row != reservation:
                return
            # Bodies stay unchanged and may be inaccessible. The manifest delta is
            # the entire snapshot delta and can only spend this receipt's allowance.
            before = snapshot_bytes(index)
            finished = now()
            row.update(
                status="discarded",
                reason="Access or project content changed. No result was delivered.",
                usage={
                    k: usage[k] for k in counters if type(usage.get(k)) is int and usage[k] >= 0
                },
                elapsed_ms=elapsed_ms,
                finished=finished,
            )
            index.update(revision=index["revision"] + 1, updated=finished)
            if snapshot_bytes(index) - before > RECEIPT_RESERVE_BYTES:
                raise ValueError("Discarded receipt exceeds its reserved space.")
            self._write(project, index)

    def _resources(self, project, state, previous, collection, pending):
        field = BODIES[collection]
        existing = previous.get(collection, [])
        items = state[collection]
        if len(items) < len(existing) or len({item["id"] for item in items}) != len(items):
            raise ContentError("Project resources must be append-only.")
        records, bodies = [], []
        for position, item in enumerate(items):
            meta = item.copy()
            data = meta.pop(field)
            if position < len(existing):
                old = existing[position]
                raw = self._verified(project, collection, old)
                if meta != old or _json(data) != _json(_decode(collection, raw)):
                    raise ContentError("Existing project content cannot be edited.")
            else:
                raw = meta.pop("_original", data).encode() if collection == "files" else _json(data)
                if collection == "files" and _decode(collection, raw) != data:
                    raise ContentError("Project content does not match its source.")
                meta["content"] = binding(
                    project, collection, meta, raw, state["revision"], "created"
                )
                pending.append((self._path(project, collection, meta), raw))
            records.append(meta)
            bodies.append(raw.decode() if collection == "files" else data)
        return records, bodies

    def commit(self, project, state, previous, *, authorize=None):
        folder = self.folder(project)
        if (state["tenant"], state["id"], state["revision"]) != (
            project.tenant_id,
            project.project_id,
            previous + 1,
        ):
            raise ValueError("Invalid project update")
        if not previous:
            folder.mkdir(mode=0o700, parents=True, exist_ok=True)
        with _writer(folder):
            if authorize is not None:
                authorize()
            if previous == 0:
                # Allow retry after interruption while creating empty subdirectories.
                if any(
                    child.name not in BODIES
                    or child.is_symlink()
                    or not child.is_dir()
                    or any(child.iterdir())
                    for child in folder.iterdir()
                ):
                    raise ValueError("This project already exists.")
                for sub in BODIES:
                    (folder / sub).mkdir(mode=0o700, exist_ok=True)
                before = {}
            else:
                before = self._index(project)
                if before["revision"] != previous:
                    raise ValueError("This project changed in another tab. Reload before editing.")
            index = dict(state, schema=SCHEMA)
            history = before.get("settings_history", [])
            if (
                not previous
                or state.get("settings_revision") == state["revision"]
                or any(state[k] != before[k] for k in ("name", "instructions"))
            ):
                history.append(
                    settings(
                        state,
                        origin="created" if not previous else "edited",
                        previous=history[-1]["stamp"] if history else None,
                    )
                )
            index["settings_history"] = history
            index["settings_revision"] = history[-1]["revision"]
            pending, bodies = [], {}
            for collection in BODIES:
                index[collection], bodies[collection] = self._resources(
                    project, state, before, collection, pending
                )
            _check_snapshot(index, bodies)
            staged = []

            def check_publication():
                if authorize is None:
                    return
                try:
                    authorize()
                except PermissionError:
                    # The writer lock is still held and the old manifest is authoritative.
                    # Never remove an existing object, including one from a prior attempt.
                    for body in staged:
                        body.unlink(missing_ok=True)
                    raise

            for path, raw in pending:
                if _publish(path, raw, check_publication):
                    staged.append(path)
            self._write(project, index, check_publication)
            state.update(schema=SCHEMA, settings_revision=index["settings_revision"])
            for collection in BODIES:
                for item, meta in zip(state[collection], index[collection], strict=True):
                    item.pop("_original", None)
                    item["content"] = meta["content"]

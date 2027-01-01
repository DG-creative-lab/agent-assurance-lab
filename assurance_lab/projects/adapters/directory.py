"""One local directory per project. Immutable files are written before the atomic index."""

import json
import os
import re
from pathlib import Path
from threading import RLock
from uuid import uuid4

from assurance_lab.contracts import Project

from ..domain import find, now

LOCK = RLock()


def _safe(value):
    if not isinstance(value, str) or not re.fullmatch("[a-zA-Z0-9_-]{1,80}", value):
        raise PermissionError("Invalid project identifier")
    return value


def _save(path, data):
    tmp = path.with_name(uuid4().hex + ".tmp")
    with tmp.open("x", encoding="utf-8") as f:
        os.chmod(tmp, 0o600)
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(path)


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

    def _index(self, p):
        index = self.folder(p) / "project.json"
        if index.is_symlink() or not index.is_file():
            raise PermissionError("Project unavailable")
        state = json.loads(index.read_text(encoding="utf-8"))
        if (state["tenant"], state["id"]) != (p.tenant_id, p.project_id):
            raise PermissionError("Invalid project scope")
        return state

    def summary(self, p):
        state = self._index(p)
        return {k: state[k] for k in ("id", "name", "updated")}

    def _path(self, p, collection, item):
        base = self.folder(p) / collection
        path = base / (_safe(item["id"]) + (".txt" if collection == "files" else ".json"))
        if path.resolve() != path:
            raise PermissionError("Invalid resource location")
        return path

    def validation_history(self, project):
        state = self._index(project)
        return state.get("validation_cases", []), state.get("validation_notes", [])

    def file_snapshot(self, project):
        """Immutable files are loaded only after scope, revision and budget checks."""
        state = self._index(project)
        files = state["files"]
        return (
            state["revision"],
            len(files),
            (
                {**item, "text": self._path(project, "files", item).read_text(encoding="utf-8")}
                for item in files
            ),
        )

    def read(self, project):
        state = self._index(project)
        for collection in ("files", "artefacts"):
            for item in state[collection]:
                content = self._path(project, collection, item).read_text(encoding="utf-8")
                if collection == "files":
                    item["text"] = content
                else:
                    item["data"] = json.loads(content)
        return state

    def discard_pending_read(self, project, ledger, reservation, usage, elapsed_ms):
        """Close only this reservation, without loading files or artefacts after revocation."""
        if ledger not in ("citation_checks", "evidence_runs"):
            raise PermissionError
        with LOCK:
            index = self._index(project)
            row = find(index.get(ledger, []), reservation["id"])
            if row["status"] != "pending" or row != reservation:
                return
            finished = now()
            row.update(
                status="discarded",
                reason="Access changed during the check. No result was delivered.",
                usage={
                    k: usage[k]
                    for k in ("requests", "input_tokens", "output_tokens")
                    if type(usage.get(k)) is int and usage[k] >= 0
                },
                elapsed_ms=elapsed_ms,
                finished=finished,
            )
            index.update(revision=index["revision"] + 1, updated=finished)
            _save(
                self.folder(project) / "project.json",
                json.dumps(index, ensure_ascii=False, indent=2),
            )

    def commit(self, project, state, previous):
        folder = self.folder(project)
        with LOCK:
            if (state["tenant"], state["id"], state["revision"]) != (
                project.tenant_id,
                project.project_id,
                previous + 1,
            ):
                raise ValueError("Invalid project update")
            if previous == 0:
                folder.mkdir(mode=0o700, parents=True, exist_ok=False)
                for sub in ("files", "artefacts"):
                    (folder / sub).mkdir(mode=0o700)
            elif self._index(project)["revision"] != previous:
                raise ValueError("This project changed in another tab. Reload before editing.")
            index = state.copy()
            for collection, field in (("files", "text"), ("artefacts", "data")):
                index[collection] = []
                for item in state[collection]:
                    meta = item.copy()
                    data = meta.pop(field)
                    path = self._path(project, collection, item)
                    if not path.exists():
                        _save(
                            path,
                            data
                            if field == "text"
                            else json.dumps(data, ensure_ascii=False, indent=2),
                        )
                    index[collection].append(meta)
            _save(folder / "project.json", json.dumps(index, ensure_ascii=False, indent=2))

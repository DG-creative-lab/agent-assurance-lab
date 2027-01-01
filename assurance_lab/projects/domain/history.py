"""Integrity contracts for the local project manifest. Content pins never grant access."""

import json
from hashlib import sha256

from .observations import digest

PROJECT_LIMIT_BYTES = 16_000_000
RECEIPT_RESERVE_BYTES = 250_000
READ_LEDGERS = ("collections", "probes", "citation_checks", "evidence_runs")


class ContentError(ValueError):
    """The project cannot safely supply the requested evidence."""


class LegacyProject(ValueError):
    """A pre-history manifest requires an explicitly accepted baseline."""


def normalise(value):
    return value.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")


def binding(project, collection, item, raw, revision, origin):
    """Hash bytes before decoding, newline conversion or JSON parsing."""
    file = collection == "files"
    metadata = {
        "sha256": sha256(raw).hexdigest(),
        "bytes": len(raw),
        "format": item["name"].rsplit(".", 1)[-1].lower() if file else "json",
        "project_revision": revision,
        "origin": origin,
    }
    scope = [project.tenant_id, project.project_id, collection, item["id"]]
    metadata["revision"] = digest([scope, item.get("name"), item.get("kind"), metadata])
    return metadata


def settings(state, *, origin, previous=None):
    entry = {
        "revision": state["revision"],
        "name": state["name"],
        "instructions": state["instructions"],
        "recorded": state["updated"],
        "previous": previous,
        "origin": origin,
    }
    return {**entry, "stamp": digest([state["tenant"], state["id"], entry])}


def current_settings(state):
    previous = 0
    predecessor = None
    for row in state.get("settings_history", []):
        entry = row.copy()
        stamp = entry.pop("stamp", None)
        if (
            stamp != digest([state["tenant"], state["id"], entry])
            or entry["previous"] != predecessor
            or not previous < row["revision"] <= state["revision"]
        ):
            raise ContentError("Invalid project settings history.")
        previous = row["revision"]
        predecessor = stamp
    if not previous or previous != state.get("settings_revision"):
        raise ContentError("Project settings revision mismatch.")
    return state["settings_history"][-1]


def snapshot_bytes(state):
    return len(json.dumps(state, ensure_ascii=False).encode())


def check_capacity(state):
    """Every outstanding read owns its allowance until its receipt is finalised."""
    pending = sum(
        row.get("status") == "pending" for ledger in READ_LEDGERS for row in state.get(ledger, [])
    )
    size = snapshot_bytes(state)
    if size > PROJECT_LIMIT_BYTES:
        raise ValueError("This local project has reached its 16 MB limit")
    if size + pending * RECEIPT_RESERVE_BYTES > PROJECT_LIMIT_BYTES:
        raise ValueError(
            "Insufficient project space for a collection receipt. "
            "Each pending read reserves space until it finishes or is closed."
        )

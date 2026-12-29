"""Local operator-only study journal. Reserve before calling any provider."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime


@contextmanager
def transaction(path):
    path.parent.mkdir(exist_ok=True, parents=True)
    db = sqlite3.connect(path, isolation_level=None)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute(
            "CREATE TABLE IF NOT EXISTS events (id INTEGER PRIMARY KEY, at TEXT, kind TEXT, data TEXT)"
        )
        yield db
        db.commit()
    finally:
        db.close()


def append(db, kind, data):
    db.execute(
        "INSERT INTO events (at,kind,data) VALUES (?,?,?)",
        (datetime.now(UTC).isoformat(), kind, json.dumps(data, allow_nan=False)),
    )


def journal(path):
    def record(kind, data):
        with transaction(path) as db:
            if kind == "started" and db.execute("SELECT 1 FROM events").fetchone():
                raise ValueError("Study already started. Inspect history before any new study.")
            append(db, kind, data)

    return record


def transact_review(path, decide, action):
    with transaction(path) as db:
        events = [
            (kind, json.loads(data))
            for kind, data in db.execute("SELECT kind,data FROM events ORDER BY id")
        ]
        summary, event = decide(events, action)
        if event:
            append(db, action, event)
            summary, _ = decide([*events, (action, event)], "status")
        return summary

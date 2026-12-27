"""One disposable FTS5 index per project. No writes to the original documents."""

import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

from assurance_lab.contracts import Project

from ..domain import Document, Hit

SCHEMA = "passages-v2"


def signature(project, docs):
    h = hashlib.sha256()
    for item in [
        (SCHEMA, project.tenant_id, project.project_id),
        *((d.key, d.name, d.kind, d.created, d.body) for d in docs),
    ]:
        h.update(json.dumps(item, ensure_ascii=False).encode())
    return h.hexdigest()


def passages(docs):
    for doc in docs:
        # Overlap protects identifiers at character boundaries.
        for start in range(0, max(1, len(doc.body)), 1100):
            yield doc.key, start, doc.name, doc.body[start : start + 1200]


class SQLiteIndex:
    def __init__(self, project: Project, folder: Path):
        self.project = project
        self.path = folder / "retrieval.sqlite"

    def search(self, project: Project, documents: list[Document], terms: tuple[str, ...]):
        if project != self.project or self.path.is_symlink():
            raise PermissionError("Search scope unavailable")
        if not terms:
            return []
        # All terms are quoted literals, including words such as OR and NEAR.
        match = " OR ".join('"' + term.replace('"', '""') + '"' for term in terms)
        fingerprint = signature(project, documents)
        try:
            with closing(sqlite3.connect(self.path)) as db, db:
                self.path.chmod(0o600)
                db.execute("BEGIN IMMEDIATE")
                db.execute("CREATE TABLE IF NOT EXISTS snapshot (digest TEXT PRIMARY KEY)")
                if db.execute("SELECT digest FROM snapshot").fetchone() != (fingerprint,):
                    db.execute("DROP TABLE IF EXISTS document")
                    db.execute("""CREATE TABLE document (
                        id TEXT PRIMARY KEY, kind TEXT, name TEXT, created TEXT, digest TEXT
                    )""")
                    db.executemany(
                        "INSERT INTO document VALUES (?,?,?,?,?)",
                        (
                            (
                                d.key,
                                d.kind,
                                d.name,
                                d.created,
                                hashlib.sha256(d.body.encode()).hexdigest(),
                            )
                            for d in documents
                        ),
                    )
                    db.execute("DROP TABLE IF EXISTS passage")
                    db.execute(
                        "CREATE VIRTUAL TABLE passage USING fts5(doc UNINDEXED, pos UNINDEXED, name, body, tokenize='unicode61 remove_diacritics 0')"
                    )
                    db.executemany("INSERT INTO passage VALUES (?,?,?,?)", passages(documents))
                    db.execute("DELETE FROM snapshot")
                    db.execute("INSERT INTO snapshot VALUES (?)", (fingerprint,))
                rows = db.execute(
                    """SELECT doc,pos,passage.name,body FROM passage JOIN document ON document.id=doc
                           WHERE passage MATCH ?
                           ORDER BY bm25(passage,0,0,2,1),document.created DESC,doc,pos""",
                    (match,),
                )
                hits = []
                found = set()
                for key, start, name, body in rows:
                    if key in found:
                        continue
                    found.add(key)
                    content = body.lower()
                    matched = tuple(t for t in terms if t in content or t in name.lower())
                    offset = min((content.index(t) for t in matched if t in content), default=0)
                    hits.append(Hit(key, start + offset, matched))
                return hits
        except sqlite3.Error as exc:
            raise ValueError(
                "Local search unavailable. Choose a file manually or rebuild the index."
            ) from exc

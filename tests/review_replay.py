"""Scripted ratings check local reuse and invalidation. No models or client files."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from assurance_lab.bootstrap import local_dispatch
from assurance_lab.projects.domain.history import ContentError
from tests.retrieval_cases import PANELS


def replay():
    counts = {
        stage: 0
        for stage in (
            "before",
            "rated",
            "restart",
            "unrelated",
            "blocked",
            "restored",
        )
    }
    for docs, cases in PANELS.values():
        replay_panel(docs, cases, counts)
    return counts


def replay_panel(docs, cases, counts):
    with TemporaryDirectory() as root:
        app = local_dispatch(Path(root), demo=True)

        def call(action, **data):
            prefix = "/api/p/Commerce/"
            state = app(prefix + "open", {})["state"]
            return app(prefix + action, {"revision": state["revision"], **data})

        def search(q):
            return call("suggest", text=q, method="auto")["matches"]

        sources = []
        for doc in docs:
            state = call("upload", name="note.txt", text=doc)["state"]
            sources.append(state["files"][-1]["id"])
        for q, expected in cases:
            hits = search(q)
            counts["before"] += sum(bool(h["review"]) for h in hits)
            for hit in hits:
                value = (
                    "useful"
                    if expected is not None and sources[expected] == hit["id"]
                    else "insufficient"
                )
                call(
                    "review-match",
                    text=q,
                    method="auto",
                    review_key=hit["review_key"],
                    value=value,
                )
                counts["rated"] += 1

        def rated():
            return [(q, h["id"]) for q, _ in cases for h in search(q) if h["review"]]

        app = local_dispatch(Path(root), demo=True)
        counts["restart"] += len(rated())
        call("upload", name="unrelated.txt", text="Unrelated memo")
        counts["unrelated"] += len(rated())

        path = Path(root) / "local" / "Commerce" / "files" / (sources[0] + ".txt")
        original = path.read_bytes()
        path.write_bytes(original + b" Revised.")
        try:
            rated()
        except ContentError:
            counts["blocked"] += 1
        else:
            raise AssertionError("Replaced content reached retrieval.")
        path.write_bytes(original)
        counts["restored"] += len(rated())


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))

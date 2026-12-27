"""Scripted ratings check local reuse and invalidation. No models or client files."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from assurance_lab.bootstrap import local_dispatch
from tests.retrieval_cases import PANELS


def replay():
    counts = {
        stage: 0
        for stage in (
            "before",
            "rated",
            "restart",
            "unrelated",
            "replaced",
            "stale",
            "fresh_candidates",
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

        def check_visible():
            for q, _ in cases:
                for hit in search(q):
                    if not hit["review"]:
                        counts["fresh_candidates"] += 1
                    if hit["review"] and hit["id"] == sources[0]:
                        counts["stale"] += 1

        # Simulate changing exactly one record in each disposable project.
        path = Path(root) / "local" / "Commerce" / "files" / (sources[0] + ".txt")
        path.write_text(docs[0] + " Revised.")
        remaining = rated()
        counts["replaced"] += len(remaining)
        check_visible()


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2))

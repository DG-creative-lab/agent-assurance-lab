"""Select whole, overlapping test suites for the tree GitHub is testing."""

import json
import os
import subprocess
from pathlib import Path

ALL = frozenset({"python", "postgres", "web"})
DATABASE = frozenset({"python", "postgres"})


def affected(path: str) -> frozenset[str]:
    # Documentation is an allowlist. A SKILL.md under the application is runtime input.
    if (
        path in {"README.md", "web/README.md"}
        or (path.startswith("docs/") and path.endswith(".md"))
        or (path.startswith("assurance_lab/") and path.endswith("/README.md"))
    ):
        return frozenset()
    if path.startswith("docs/") and path.endswith(".csv"):
        return frozenset({"python"})
    if path in {
        "assurance_lab/commerce/adapters/http.py",
        "assurance_lab/commerce/adapters/web_assets.py",
        "web/e2e/host.py",
    }:
        return frozenset({"python", "web"})
    if path.startswith("web/"):
        if path == "web/challenge-review.html" or (
            path.startswith("web/src/") and path.endswith(".json")
        ):
            return frozenset({"python", "web"})
        return frozenset({"web"})
    if path.startswith("migrations/"):
        return frozenset({"postgres"})
    if (
        path.startswith(
            (
                "tests/postgres_",
                "tests/test_workspace.",
                "tests/test_evidence.",
                "tests/test_experiments.",
            )
        )
        or path == "tests/__init__.py"
    ):
        return DATABASE
    if path.startswith(
        (
            "tests/",
            "assurance_lab/commerce/",
            "assurance_lab/harness/",
            "assurance_lab/projects/",
            "assurance_lab/planning/",
        )
    ):
        return frozenset({"python"})
    if (
        path.startswith(
            (
                "assurance_lab/workspace/",
                "assurance_lab/experiments/",
                "assurance_lab/evidence/",
                "assurance_lab/plugins/",
            )
        )
        or path == "assurance_lab/contracts.py"
    ):
        return DATABASE
    # Includes bootstrap, build inputs, CI and newly introduced top-level areas.
    return ALL


def select(paths: list[str]) -> list[str]:
    return sorted(frozenset().union(*(affected(p) for p in paths)) if paths else ALL)


def changed_paths(base: str) -> list[str]:
    """Diff the synthetic merge against its actual first parent, including deletions."""
    if not base:
        return []
    parent = subprocess.check_output(["git", "rev-parse", "HEAD^1"], text=True).strip()
    if parent != base:
        return []
    raw = subprocess.check_output(
        ["git", "diff", "--no-renames", "--name-only", "-z", parent, "HEAD", "--"]
    )
    return [os.fsdecode(p) for p in raw.split(b"\0") if p]


if __name__ == "__main__":
    suites = select(changed_paths(os.environ.get("PR_BASE", "")))
    print("Always checking selection policy and documentation. Additional suites:", suites)
    with Path(os.environ["GITHUB_OUTPUT"]).open("a") as output:
        print("suites=" + json.dumps(suites), file=output)

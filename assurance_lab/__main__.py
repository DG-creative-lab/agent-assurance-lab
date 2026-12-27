"""Local previews using synthetic sessions and temporary in-memory records."""

import argparse
import json
from pathlib import Path

from .bootstrap import (
    local_workspace,
    memory_experiment,
    openai_memory_experiment,
    preview_catalogue,
    preview_evidence,
    preview_experiment,
)
from .workspace.domain import Project


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument(
        "--workspace", action="store_true", help="Open the local commerce workspace server"
    )
    modes.add_argument(
        "--experiment", action="store_true", help="Score and replay a synthetic trial"
    )
    modes.add_argument(
        "--evidence",
        nargs="*",
        type=Path,
        metavar="FILE",
        help="Review the synthetic example or import sanitised synthetic JSON revisions in order",
    )
    modes.add_argument(
        "--memory", choices=["rules", "model", "gepa"], help="Run a synthetic memory evaluation"
    )
    modes.add_argument(
        "--memory-openai",
        metavar="ORG_ID",
        help="Run synthetic GEPA with the personal OpenAI key (billable, up to 54 requests)",
    )
    modes.add_argument("--demo", action="store_true", help="Run isolated BYOK demo on port 8767")
    args = parser.parse_args()
    if args.memory or args.memory_openai:
        import sys
        from contextlib import redirect_stdout

        with redirect_stdout(sys.stderr):
            report = (
                openai_memory_experiment(args.memory_openai)
                if args.memory_openai
                else memory_experiment(args.memory)
            )
        print(json.dumps(report, indent=2))
        return
    if args.workspace or args.demo:
        local_workspace(demo=args.demo)
        return
    if args.experiment:
        print(preview_experiment())
        return
    paths = args.evidence
    if paths is not None:
        try:
            print(preview_evidence(*(path.read_text(encoding="utf-8") for path in paths)))
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        return
    catalogue = preview_catalogue()
    print("Agent Assurance Lab | Synthetic workspace preview | Avery | Manifests only")
    for tenant_id in ("north", "south"):
        project = Project(tenant_id, "pilot")
        print(f"\n{tenant_id.title()} / {project.project_id}")
        for plugin in catalogue(project):
            print(f"  {plugin.name} ({plugin.version}) · {plugin.question}")


if __name__ == "__main__":
    main()

"""Local previews using synthetic sessions and temporary in-memory records."""

import argparse
import json
from pathlib import Path

from .bootstrap import (
    adjudication_report,
    challenge_report,
    completeness_report,
    cost_report,
    formation_report,
    live_authority,
    live_calibration,
    live_challenges,
    live_discovery,
    live_hybrid,
    live_lessons,
    live_passage_study,
    live_transfer,
    local_workspace,
    memory_experiment,
    merchant_report,
    openai_memory_experiment,
    passage_release,
    preview_catalogue,
    preview_evidence,
    preview_experiment,
    replay_passage_study,
    study_recording,
    substitution_report,
)
from .workspace.domain import Project


def _challenger(path):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("Supply a complete candidate recording.")
    return data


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
    modes.add_argument(
        "--skill-study-openai",
        metavar="ORG_ID",
        help="One fictional passage study with Terra and GEPA (billable, up to 60 requests)",
    )
    modes.add_argument(
        "--skill-replay", action="store_true", help="Verify the frozen passage comparison offline"
    )
    modes.add_argument(
        "--skill-release",
        choices=["status", "approve", "rollback"],
        help="Inspect or change the local personal reader",
    )
    modes.add_argument(
        "--reader-challenges",
        choices=["replay", "blind", "form"],
        help="Verify the diagnostic replay or export an unlabelled review packet",
    )
    modes.add_argument(
        "--compare-reviews",
        nargs=2,
        type=Path,
        metavar="FILE",
        help="Compare two completed blind review packets offline",
    )
    modes.add_argument(
        "--challenge-openai",
        metavar="ORG_ID",
        help="Run the frozen diagnostic panel once (billable, up to 60 calls)",
    )
    modes.add_argument(
        "--repeat-openai",
        metavar="ORG_ID",
        help="Four rounds on public merchant evidence (billable, 64 calls)",
    )
    modes.add_argument(
        "--merchant-repeats",
        choices=["replay", "form"],
        help="Verify the repeat study or prepare its blind form",
    )
    modes.add_argument(
        "--adjudication-form",
        type=Path,
        nargs=2,
        metavar="REVIEW",
        help="Create an offline adjudication form from two complete reviews",
    )
    modes.add_argument(
        "--adjudicate",
        type=Path,
        nargs=3,
        metavar="FILE",
        help="Verify two reviews and a separate adjudicator export, then score offline",
    )
    modes.add_argument(
        "--evidence-completeness",
        action="store_true",
        help="Replay merchant evidence completeness offline",
    )
    modes.add_argument(
        "--hybrid-openai",
        metavar="ORG_ID",
        help="Run the 112-call public and fictional comparison once",
    )
    modes.add_argument(
        "--hybrid-replay",
        action="store_true",
        help="Verify and score the saved claim comparison offline",
    )
    modes.add_argument(
        "--formation", action="store_true", help="Replay fictional knowledge formation offline"
    )
    modes.add_argument(
        "--lessons", action="store_true", help="Replay the held-out lesson comparison offline"
    )
    modes.add_argument(
        "--lessons-openai",
        metavar="ORG_ID",
        help="Record the fixed fictional lesson study (billable, up to 98 calls)",
    )
    modes.add_argument(
        "--authority-openai",
        metavar="ORG_ID",
        help="Bounded public study with up to 11 calls including three hosted searches (billable)",
    )
    modes.add_argument(
        "--authority",
        action="store_true",
        help="Replay public searches and candidate lessons offline",
    )
    modes.add_argument(
        "--discovery-openai",
        metavar="ORG_ID",
        help="Record a bounded public discovery study (billable, up to 60 requests)",
    )
    modes.add_argument(
        "--discovery", action="store_true", help="Replay public evidence discovery offline"
    )
    modes.add_argument(
        "--calibration-openai",
        metavar="ORG_ID",
        help="Record 48 fictional next-step reads once (billable)",
    )
    modes.add_argument(
        "--calibration",
        action="store_true",
        help="Replay evidence sufficiency and next-step decisions offline",
    )
    modes.add_argument(
        "--merchant-transfer-openai",
        metavar="ORG_ID",
        help="Record 48 public merchant reads once (billable)",
    )
    modes.add_argument(
        "--merchant-transfer", action="store_true", help="Verify the paired merchant replay offline"
    )
    modes.add_argument(
        "--substitutions",
        action="store_true",
        help="Replay the diagnostic model, skill and rule comparisons offline",
    )
    modes.add_argument(
        "--substitution-replay",
        type=Path,
        metavar="REPORT",
        help="Compare one complete challenger recording with the published control offline",
    )
    modes.add_argument(
        "--substitution-openai",
        nargs=2,
        metavar=("ORG_ID", "MODEL"),
        help="Record a model or packaged skill challenger (billable, 112 calls)",
    )
    parser.add_argument(
        "--challenger",
        type=Path,
        metavar="REPORT",
        help="Include a comparison recording for the local workspace operator",
    )
    parser.add_argument("--study-id")
    parser.add_argument("--reviewer")
    parser.add_argument("--reason")
    modes.add_argument("--demo", action="store_true", help="Run isolated BYOK demo on port 8767")
    modes.add_argument(
        "--generalisation",
        action="store_true",
        help="Replay pattern discovery and generalisation checks offline",
    )
    modes.add_argument(
        "--falsification",
        action="store_true",
        help="Replay paired hypothesis tests on merchant notes offline",
    )
    modes.add_argument(
        "--failures",
        action="store_true",
        help="Compare ordinary investigation and explicit falsification offline",
    )
    modes.add_argument(
        "--adaptive",
        action="store_true",
        help="Replay the adaptive acquisition study offline",
    )
    modes.add_argument(
        "--cost-study", action="store_true", help="Replay investigation costs offline"
    )
    parser.add_argument("--cost-timeout-ms", type=int, help="Project an alternative outage delay")
    parser.add_argument(
        "--cost-rates",
        type=int,
        nargs=3,
        metavar=("INPUT", "OUTPUT", "SEARCH"),
        help="Hypothetical micro-USD per input token, output token and search",
    )
    parser.add_argument("--cost-overhead-ms", type=int, help="Add serial delay per model request")
    parser.add_argument("--cost-evaluator", help="Rescore with stage-aware/v1 or full-evidence/v1")
    args = parser.parse_args()
    cost_options = {
        "timeout_ms": args.cost_timeout_ms,
        "rates": args.cost_rates,
        "overhead_ms_per_request": args.cost_overhead_ms,
        "evaluator": args.cost_evaluator,
    }
    if not args.cost_study and any(value is not None for value in cost_options.values()):
        parser.error("Cost options require --cost-study.")
    if args.challenger and not args.workspace:
        parser.error("--challenger is available only with --workspace.")
    if any([args.study_id, args.reviewer, args.reason]) and args.skill_release not in (
        "approve",
        "rollback",
    ):
        parser.error("Review metadata requires a release decision.")
    if (
        args.reader_challenges
        or args.cost_study
        or args.adaptive
        or args.failures
        or args.falsification
        or args.generalisation
        or args.formation
        or args.lessons
        or args.lessons_openai
        or args.authority_openai
        or args.authority
        or args.discovery_openai
        or args.discovery
        or args.calibration_openai
        or args.calibration
        or args.merchant_transfer_openai
        or args.merchant_transfer
        or args.substitutions
        or args.substitution_replay
        or args.substitution_openai
        or args.hybrid_replay
        or args.hybrid_openai
        or args.evidence_completeness
        or args.merchant_repeats
        or args.adjudication_form
        or args.adjudicate
        or args.compare_reviews
        or args.challenge_openai
        or args.repeat_openai
    ):
        try:
            if args.cost_study:
                result = cost_report(**cost_options)
            elif args.adaptive:
                result = study_recording("adaptive")["study"]
            elif args.failures:
                result = study_recording("failures")["study"]
            elif args.falsification:
                result = study_recording("falsification")["study"]
            elif args.generalisation:
                result = study_recording("generalisation")["study"]
            elif args.formation:
                result = formation_report()
            elif args.lessons:
                result = study_recording("lessons")["study"]
            elif args.lessons_openai:
                result = live_lessons(args.lessons_openai)
            elif args.authority_openai:
                result = live_authority(args.authority_openai)
            elif args.authority:
                result = study_recording("authority")["study"]
            elif args.discovery_openai:
                result = live_discovery(args.discovery_openai)
            elif args.discovery:
                result = study_recording("discovery")["study"]
            elif args.calibration_openai:
                result = live_calibration(args.calibration_openai)
            elif args.calibration:
                result = study_recording("calibration")["study"]
            elif args.merchant_transfer_openai:
                result = live_transfer(args.merchant_transfer_openai)
            elif args.merchant_transfer:
                result = study_recording("transfer")["study"]
            elif args.substitutions or args.substitution_replay:
                candidate = (
                    _challenger(args.substitution_replay) if args.substitution_replay else None
                )
                result = substitution_report(candidate)
            elif args.substitution_openai:
                org, model = args.substitution_openai
                result = live_hybrid(org, study_model=model)
            elif args.hybrid_replay:
                result = study_recording("sources")["hybrid"]["analysis"]["scores"]
            elif args.hybrid_openai:
                result = live_hybrid(args.hybrid_openai)
            elif args.evidence_completeness:
                result = completeness_report()
            elif args.merchant_repeats:
                result = merchant_report(args.merchant_repeats)
            elif args.adjudication_form or args.adjudicate:
                result = adjudication_report(args.adjudication_form or args.adjudicate)
            elif args.challenge_openai or args.repeat_openai:
                result = live_challenges(
                    args.challenge_openai or args.repeat_openai, repeat=bool(args.repeat_openai)
                )
            else:
                result = challenge_report(args.reader_challenges or "compare", args.compare_reviews)
        except (KeyError, ValueError, TypeError, AttributeError, OSError, RuntimeError) as exc:
            parser.error(str(exc))
        print(
            result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=2)
        )
        return
    if args.skill_replay or args.skill_release:
        try:
            result = (
                replay_passage_study()
                if args.skill_replay
                else passage_release(
                    args.skill_release,
                    study_id=args.study_id,
                    reviewer=args.reviewer,
                    reason=args.reason,
                )
            )
        except (KeyError, ValueError) as exc:
            parser.error(str(exc))
        print(json.dumps(result, indent=2))
        return
    if args.skill_study_openai:
        import sys
        from contextlib import redirect_stdout

        try:
            with redirect_stdout(sys.stderr):
                report = live_passage_study(args.skill_study_openai)
        except (ValueError, RuntimeError) as exc:
            parser.error(str(exc))
        print(json.dumps(report, indent=2))
        return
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
        candidate = None
        if args.challenger:
            try:
                candidate = _challenger(args.challenger)
                substitution_report(candidate)
            except (KeyError, ValueError, TypeError, AttributeError, OSError) as exc:
                parser.error(str(exc))
        local_workspace(demo=args.demo, challenger=candidate)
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

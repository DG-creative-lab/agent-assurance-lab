"""Bounded investigation. Only one passage at a time crosses the reader boundary."""

from ..domain.sufficiency import decide
from .validator import assess


def investigate_sources(plan, reader, check_access):
    steps = []
    while True:
        decision = decide(plan, steps)
        if decision["action"] not in {"read", "challenge"}:
            return {
                "status": "completed"
                if all(s["status"] == "assessed" for s in steps)
                else "failed",
                "steps": steps,
                "decision": decision,
            }
        source = plan["sources"][len(steps)]
        case = {k: plan[k] for k in ("claim", "product", "market")}
        case.update(captured=source["captured"], passage=source["passage"])
        check_access()
        steps.append({"file": source["file"], "action": decision["action"], **assess(case, reader)})

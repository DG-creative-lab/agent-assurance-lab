"""Bounded investigation. Only one passage at a time crosses the reader boundary."""

from ..domain.sufficiency import decide
from ..ports import Passage, ReadPassage
from .validator import checked_read


def investigate_sources(plan, read: ReadPassage, check_access):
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
        case = Passage(
            claim=plan["claim"],
            product=plan["product"],
            market=plan["market"],
            captured=source["captured"],
            passage=source["passage"],
        )
        check_access()
        steps.append(
            {"file": source["file"], "action": decision["action"], **checked_read(read, case)}
        )

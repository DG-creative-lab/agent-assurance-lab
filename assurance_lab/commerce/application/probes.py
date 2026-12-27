"""The collector sees the public query. Only the local assessment sees the target."""

from ..domain import Comparison
from ..ports import CollectionError, Methods, NoAnswer, RunProbe
from . import investigate


def run_probe(plan: dict, provider: RunProbe, methods: Methods, check_access):
    usage = {"requests": 0, "provider_ids": []}

    def before_request():
        if usage["requests"] >= plan["max_requests"]:
            raise CollectionError("failed")
        check_access()
        usage["requests"] += 1

    public = {k: v for k, v in plan.items() if k not in {"target", "target_in_prompt", "chat"}}
    try:
        capture, links = provider(public, before_request, usage)
        if (
            capture.surface != plan["surface"]
            or capture.question != plan["question"]
            or capture.market != plan["market"]
        ):
            raise CollectionError("failed")
        report = investigate(capture, Comparison(target=plan["target"]), methods)
        report["inline_citations"] = links
        return {"status": "observed", "usage": usage, "report": report}
    except NoAnswer:
        return {
            "status": "unavailable",
            "usage": usage,
            "reason": "No supported AI answer text was returned. This cannot establish an omission.",
        }
    except CollectionError as exc:
        reasons = {
            "denied": "Provider denied access. Check the account and permissions.",
            "limited": "Provider quota or rate limit reached. Check usage before retrying.",
            "timed_out": "Provider timed out. The request may still have been billed.",
            "failed": "No verifiable response. Check provider usage before another attempt.",
        }
        cause = str(exc) if str(exc) in reasons else "failed"
        return {
            "status": "failed" if cause == "limited" else cause,
            "usage": usage,
            "reason": reasons[cause],
        }

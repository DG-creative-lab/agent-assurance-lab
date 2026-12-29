"""The collector sees the public query. Only the local assessment sees the target."""

from dataclasses import asdict

from ..domain import Comparison
from ..domain.probes import search_disposition
from ..domain.quality import scoring_text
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
        if plan["provider"] == "openai":
            disposition = search_disposition(usage)
            if disposition == "failed":
                raise CollectionError("search_events")
            if disposition == "review":
                return {
                    "status": "failed",
                    "usage": usage,
                    "reason": "Expected a single completed search. An extra event is unresolved. Answer held for review.",
                    "quarantine": {"capture": asdict(capture), "inline_citations": links},
                }
        if not scoring_text(capture.surface, capture.answer):
            raise NoAnswer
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
            "free_quota": "Could not verify enough free SerpApi searches. No search sent.",
            "denied": "Provider denied access. Check the account and permissions.",
            "limited": "Provider quota or rate limit reached. Check usage before retrying.",
            "timed_out": "Provider timed out. The request may still have been billed.",
            "missing_endpoint": "OpenAI returned 404. Check the configured model and endpoint.",
            "search_events": "Expected a single completed web search event. Check provider usage.",
            "incomplete": "The response did not complete. Check provider usage.",
            "failed": "No verifiable response. Check provider usage before another attempt.",
        }
        cause = str(exc) if str(exc) in reasons else "failed"
        return {
            "status": cause if cause in {"denied", "timed_out"} else "failed",
            "usage": usage,
            "reason": reasons[cause],
        }

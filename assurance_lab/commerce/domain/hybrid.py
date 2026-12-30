"""Claim triage is a recommendation. No authority to change evidence or dismiss an alert."""

from . import claim_change

VERSION = "claim-hybrid/v1"
TOOL = "compare-claim/v1"
VERDICTS = ("same", "changed", "uncertain")
DEFER = frozenset({"quote_missing", "context_changed"})


def judge(evidence, response):
    if not isinstance(response, dict) or set(response) != {"verdict", "quote"}:
        raise ValueError("Unexpected comparison output")
    verdict, quote = response["verdict"], response["quote"]
    if (
        verdict not in VERDICTS
        or not isinstance(quote, str)
        or len(quote) > 1500
        or quote not in evidence["latest"]
        or (verdict != "uncertain" and not quote.strip())
    ):
        raise ValueError("Unanchored comparison")
    return {"verdict": verdict, "quote": quote}


def priority(result):
    return "watch" if result["verdict"] == "same" else "review"


# Only these two shortcuts are eligible for substitution. All other gates stay fixed.
ROUTES = ("original", "scoped_change", "delegate_changes", "delegate_retained")


def comparable_price(evidence):
    """Would the unchanged-price check pass if only this one amount were restored?"""
    claim, latest = evidence["claim"], evidence["latest"]
    old = claim_change.PRICE.search(claim)
    amounts = list(claim_change.PRICE.finditer(latest))
    if old is None or len(amounts) != 1:
        return False
    current = amounts[0]
    restored = latest[: current.start()] + old.group() + latest[current.end() :]
    previous = evidence["previous"]
    return claim_change._retained(claim, previous, previous, restored, evidence["product"])


def needs_read(impact, evidence=None, *, route="original"):
    """The caller has already checked source eligibility and the prior assessment."""
    if route not in ROUTES:
        raise ValueError("Unknown claim routing policy.")
    if not impact or len(impact.get("claims", ())) != 1:
        return False
    reason = impact["claims"][0]["reason"]
    if impact["priority"] == "watch":
        return reason == "value_retained" and route == "delegate_retained"
    if impact["priority"] != "review":
        return False
    if reason == "value_changed":
        return route == "delegate_changes" or (
            route == "scoped_change" and not comparable_price(evidence)
        )
    return reason in DEFER

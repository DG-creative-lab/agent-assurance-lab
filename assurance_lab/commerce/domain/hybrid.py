"""Claim triage is a recommendation. No authority to change evidence or dismiss an alert."""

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


def needs_read(impact):
    """Only ambiguity in a single previously supported, exact binding can be delegated."""
    return (
        impact is not None
        and impact.get("priority") == "review"
        and len(impact.get("claims", ())) == 1
        and impact["claims"][0]["reason"] in DEFER
    )

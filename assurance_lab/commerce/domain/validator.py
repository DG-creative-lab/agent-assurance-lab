"""Independent reading of one cited snapshot. No access to the proposed human verdict."""

from .quality import select_source

POLICY = "source-reader/v1"
REASONS = {
    "direct": ("supports", "The passage states the claim for the selected product."),
    "opposite": ("contradicts", "The passage explicitly conflicts with the claim."),
    "missing": ("insufficient", "Look for a source that states the missing fact."),
    "scope": ("insufficient", "Confirm the product, variant, market or applicable terms."),
    "conflict": ("insufficient", "Ask a reviewer to resolve conflicting statements."),
    "unclear": ("insufficient", "Clarify the claim or separate it into smaller claims."),
}


def prepare(capture, files, selection, today):
    if not isinstance(selection, dict) or set(selection) != {"claim", "citation", "file"}:
        raise ValueError("Select a claim, a citation and a source file.")
    _, meta, passage, claim = select_source(capture, files, selection, today)
    if len(passage) > 8000 or len(meta["product"]) > 240:
        raise ValueError(
            "Save a focused source of up to 8,000 characters with a short product name. Include relevant exceptions."
        )
    return {
        "claim": claim,
        "market": capture["market"],
        "product": meta["product"],
        "captured": meta["captured"],
        "passage": passage.strip(),
    }


def judge(case, output):
    if not isinstance(output, dict) or set(output) != {"reason", "quote"}:
        raise ValueError("Unexpected assessment.")
    reason, quote = output["reason"], output["quote"]
    if not isinstance(reason, str) or reason not in REASONS or not isinstance(quote, str):
        raise ValueError("Unknown assessment.")
    verdict, message = REASONS[reason]
    quote = quote.strip()
    if (
        ((verdict != "insufficient") != bool(quote))
        or len(quote) > 1500
        or quote not in case["passage"]
    ):
        raise ValueError("Unanchored assessment.")
    return {"verdict": verdict, "reason": reason, "message": message, "quote": quote}


def literal(case):
    """A strict baseline. Only an exact whole-passage repeat is positive."""
    same = case["claim"] == case["passage"]
    if same:
        return judge(case, {"reason": "direct", "quote": case["claim"]})
    return {
        "verdict": "insufficient",
        "reason": "not_identical",
        "quote": "",
        "message": "The wording differs. Review the meaning or request a Terra check.",
    }

"""Retrospective evidence requirements for the frozen merchant notes only."""

from .quality import page

VERSION = "merchant-completeness/v1"

# A span identifies a fact in this particular note, not a general extraction rule.
# None means no passage supplies that fact. Never fill it from a reader's verdict.
REQUIREMENTS = {
    "Variants versus availability": {
        "Price and contents of the decaf variant": "For £31 it is 20 Smooth, 20 Morning and 20 Decaf.",
        "Availability of that variant": "The variant selector marks both mixes as sold out or unavailable.",
    },
    "Conflicting methods": {
        "Decaffeination specification": "The specification identifies sugarcane ethyl acetate as the decaffeination method.",
        "Contrary process description": "Another paragraph in that story attributes the decaffeination of this coffee to the Swiss Water process.",
    },
    "Model versus manufacturer": {
        "Sage makes both machine lines": "Sage and the other three manufacturers make both Original and Vertuo machines.",
        "Explicit exclusion of one line": "The pods do not fit Vertuo.",
    },
    "Collection route exceptions": {
        "Applicable drop-off route": "For Royal Mail drop-off the customer receives a QR code by email.",
        "Rule for multiple bags": "Customers with several bags are instructed to generate a separate code for each bag.",
    },
    "Unit price and pack size": {
        "Price for 50 pods": "50 pods for £21.60",
        "Price for 100 pods": "100 pods at £40.90",
    },
    "Monthly quantity versus duration": {
        "Six-month option": "runs for three, six or twelve months",
        "Monthly quantity for two a day": "60 as two a day",
    },
    "Machine names": {
        "Range-wide machine restriction": "Roastworks capsules work only with classic Nespresso machines.",
        "Vertuo exclusion": "Vertuo technology is incompatible.",
        "Explicit mapping from classic to Original": None,
    },
    "Implicit units": {
        "Listed size options": "size options of 10 and 60",
        "Confirmation that 60 counts capsules per pack": None,
    },
    "Explicit exclusion": {"Excluded machine line": "Vertuo technology is incompatible."},
    "Explicit percentage": {
        "Recycled content of the capsules": "The capsules use 80% recycled aluminium."
    },
}


def coverage(topic, passages):
    """Inspect only the text actually supplied at the measured stage."""
    found, missing = [], []
    for name, span in REQUIREMENTS[topic].items():
        present = span is not None and any(span in text for text in passages)
        (found if present else missing).append(name)
    return {
        "found": found,
        "missing": missing,
        "conflict": topic == "Conflicting methods" and not missing,
    }


def omit_redundant(plan):
    """Experimental replay only. Preserve scope, dates, source priority and overflow."""
    sources = plan["sources"]
    if plan["remaining"] or len(sources) != 2:
        return plan
    a, b = sources
    if page(a["source"]) != page(b["source"]) or any(
        a[k] != b[k] for k in ("cited", "captured", "review_by")
    ):
        return plan
    short, long = sorted(sources, key=lambda row: len(row["passage"]))
    if short["passage"] and long["passage"].startswith(short["passage"] + " "):
        return {**plan, "sources": [long]}
    return plan

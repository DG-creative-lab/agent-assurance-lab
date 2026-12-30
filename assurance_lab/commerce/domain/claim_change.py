"""Conservative, offline triage of earlier claims. Never produces an evidence verdict."""

import re
from decimal import Decimal

from .quality import page, scoring_text

VERSION = "claim-change/v1"
PRICE = re.compile(r"(?:£\s*|\bGBP\s+)([0-9]{1,9}(?:\.[0-9]{1,2})?)(?!\w|[.,]\d)", re.IGNORECASE)
OPTIONS = re.compile(
    r"\b(?:pack|size) options[,:]? (?:of )?(\d{1,4}) and (\d{1,4})\b", re.IGNORECASE
)
# A qualifier, comparison or second assertion needs interpretation.
QUALIFIER = re.compile(
    r"\b(?:no|not|never|only|except|excluding|if|unless|but|from|was|instead|now|"
    r"before|after|per|off|discount|subscription|members?|delivery|shipping|"
    r"unavailable|available|stock|sold|out|limited|minimum|maximum|up to|over|under)\b",
    re.IGNORECASE,
)


def _fact(text):
    prices = PRICE.findall(text)
    if len(prices) == 1 and text.count("£") + text.upper().count("GBP") == 1:
        return "price", Decimal(prices[0])
    options = OPTIONS.findall(text)
    if len(options) == 1 and not prices:
        return "options", options[0]
    return None


def _retained(claim, quote, previous, latest, product):
    """Only prioritise simple, single-value restatements for the same named product."""
    fact = _fact(claim)
    if not fact or any(_fact(t) != fact for t in (quote, previous, latest)):
        return False
    if any(QUALIFIER.search(t) for t in (claim, previous, latest)):
        return False
    # Reject additional conditions, units, currencies or subjects in the new wording.
    subject = set(re.findall(r"\w+", product.casefold())) - {"the", "a", "of", "for", "its"}
    shared = subject.intersection(*(set(t.casefold().split()) for t in (claim, quote, latest)))
    if not shared:
        return False
    pattern = PRICE if fact[0] == "price" else OPTIONS
    for text in (claim, latest):
        text = text.casefold().strip().rstrip(".")
        match = pattern.search(text)
        if not match or match.end() != len(text):
            return False
        prefix = text[: match.start()].strip()
        if fact[0] == "options":
            prefix = prefix.removesuffix(" two")
        words = set(prefix.split())
        if not words <= subject | {
            "the",
            "at",
            "is",
            "costs",
            "price",
            "for",
            "its",
            "lists",
            "has",
            "shows",
        }:
            return False
        if (words & subject) != shared:
            return False
    return True


def _reason(binding, previous, latest, product):
    claim, quote = binding["claim"], binding["quote"]
    if binding["verdict"] != "supports" or not quote or binding.get("unresolved"):
        return "unresolved"
    if len(previous) > 8000 or len(latest) > 8000:
        return "scope"
    if _retained(claim, quote, previous, latest, product):
        return "value_retained"
    fact = _fact(claim)
    if fact and _fact(quote) == fact:
        new = _fact(latest)
        if new and new[0] == fact[0] and new != fact:
            return "value_changed"
    if " ".join(quote.split()) in " ".join(latest.split()):
        return "context_changed"
    return "quote_missing"


def impacts(bindings, captures, prior, latest, product, previous_id):
    """Resolve only exact case, citation, product and eligible evidence dependencies."""
    by_file = {item["id"]: (meta, text) for item, meta, text in prior}
    result = {}
    for binding in bindings:
        case = binding["case"]
        if case not in captures or binding["file"] not in by_file:
            continue
        meta, original = by_file[binding["file"]]
        capture = captures[case]
        citation = binding["citation"]
        if (
            not any(page(url) == page(citation) for url in capture["citations"])
            or page(citation) != page(meta["source"])
            or binding["claim"] not in scoring_text(capture["surface"], capture["answer"])
        ):
            continue
        if binding["quote"] not in original:
            reason = "scope"
        else:
            reason = _reason(binding, original, latest, product)
            # Reverting a material change still merits review even if the old value returns.
            previous = by_file[previous_id][1]
            if (
                reason == "value_retained"
                and original.split() != previous.split()
                and not _retained(binding["claim"], binding["quote"], original, previous, product)
            ):
                reason = "scope"
        result.setdefault(case, []).append(
            {"ref": binding["ref"], "file": binding["file"], "reason": reason}
        )
    return {
        case: {
            "priority": "watch" if all(r["reason"] == "value_retained" for r in rows) else "review",
            "claims": rows,
        }
        for case, rows in result.items()
    }

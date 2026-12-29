"""A scoped search over project snapshots. A new source cannot repair a citation."""

from datetime import date

from . import market_code
from .quality import page, reference_kind, scoring_text, snapshots

POLICY = "evidence-sufficiency/v1"
LIMIT = 2


def prepare(capture, files, selection, today):
    if (
        not isinstance(selection, dict)
        or set(selection) != {"product", "claim"}
        or not all(isinstance(v, str) for v in selection.values())
    ):
        raise ValueError("Choose a claim and product scope.")
    product, claim = selection["product"].strip(), selection["claim"].strip()
    if len(product) > 240 or not product.isprintable():
        raise ValueError("Use a short product or variant name.")
    if not 1 <= len(claim) <= 1000 or claim not in scoring_text(
        capture["surface"], capture["answer"]
    ):
        raise ValueError("Choose exact words from the answer.")
    market = market_code(capture["market"]).upper()
    cited = [page(u) for u in capture["citations"] if reference_kind(u) == "candidate"]
    pool = []
    for (country, url), matches in snapshots(files, today).items():
        if country != market or (url not in cited and any(ref[:2] == url[:2] for ref in cited)):
            continue
        for item, meta, passage in matches:
            if (
                meta["product"].casefold() != product.casefold()
                or reference_kind(meta["source"]) != "candidate"
            ):
                continue
            pool.append(
                {
                    "file": item["id"],
                    "source": meta["source"],
                    "cited": url in cited,
                    "captured": meta["captured"],
                    "review_by": meta["review_by"],
                    "passage": passage.strip(),
                }
            )
    # A second excerpt of a page is not independent corroboration. Keep distinct
    # text to allow conflicts, but never add weight for repeated copies.
    pool.sort(
        key=lambda x: (
            cited.index(page(x["source"])) if x["cited"] else len(cited),
            -date.fromisoformat(x["captured"]).toordinal(),
            x["source"],
            x["file"],
        )
    )
    seen, selected = set(), []
    for source in pool:
        key = " ".join(source["passage"].split())
        if key not in seen:
            seen.add(key)
            if len(source["passage"]) <= 8000 and len(selected) < LIMIT:
                selected.append(source)
    return {
        "policy": POLICY,
        "product": product,
        "claim": claim,
        "market": market,
        "sources": selected,
        "remaining": len(seen) - len(selected),
    }


def decide(plan, steps):
    """Every continuation consumes a distinct source. No votes or fallback after failure."""

    def result(action, reason):
        return {"action": action, "reason": reason}

    if not plan["product"]:
        return result(
            "ask",
            "Which product, variant or machine should I check? A merchant page cannot tell me what the shopper owns.",
        )
    if any(step["status"] != "assessed" for step in steps):
        return result(
            "review", "A check failed. Inspect the source and usage before any new request."
        )
    assessments = [s["assessment"] for s in steps]
    reasons = {a["reason"] for a in assessments}
    verdicts = {a["verdict"] for a in assessments} - {"insufficient"}
    if "conflict" in reasons or len(verdicts) > 1:
        return result("review", "The evidence conflicts. Check terms and dates with a reviewer.")
    if "unclear" in reasons:
        return result(
            "clarify", "Split the claim or make its conditions explicit before checking again."
        )
    if len(steps) < min(len(plan["sources"]), LIMIT):
        if verdicts:
            return result(
                "challenge", "Check a second passage for exceptions or contradictory terms."
            )
        return result("read", "Check the next matching passage for the missing evidence.")
    if plan["remaining"]:
        return result(
            "review",
            "Some matching evidence exceeded the reading limit. Review it before deciding.",
        )
    if verdicts:
        return result(
            next(iter(verdicts)), "The checked evidence gives a direct answer within this scope."
        )
    if "scope" in reasons:
        return result("scope", "Find the exact variant or applicable terms for this market.")
    if "not_identical" in reasons:
        return result(
            "inspect", "The wording differs. Inspect the meaning or preview a Terra investigation."
        )
    return result(
        "collect",
        "Save a dated merchant passage that addresses this claim, including any exceptions.",
    )

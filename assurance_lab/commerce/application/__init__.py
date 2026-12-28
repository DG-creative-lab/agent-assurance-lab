"""One investigation per supplied observation. Evaluation traces have a separate entry point."""

from dataclasses import asdict

from ..domain import (
    Capture,
    Comparison,
    Headphones,
    OfferSnapshot,
    check_offer,
    next_step,
    offer_action,
    routing_trial,
)
from ..domain.quality import scoring_text
from ..ports import Methods, SelectOffer


def investigate(
    capture: Capture, comparison: Comparison, methods: Methods, offer: OfferSnapshot | None = None
) -> dict:
    if not methods.mention and not methods.fit:
        raise PermissionError("No investigation method available")
    if offer and not methods.fit:
        raise PermissionError("Recommendation Fit is required for catalogue checks")
    comparison.check_excerpts(capture)
    check = check_offer(capture, comparison, offer) if offer else None
    answer = scoring_text(capture.surface, capture.answer)
    if not answer:
        raise ValueError("The capture contains only interface text.")
    mention = methods.mention(answer, comparison.target) if methods.mention else None
    fit = None
    if methods.fit:
        fit = methods.fit({"requirement": comparison.required}, {"requirement": comparison.offered})
    title, owner, alternative, retest = next_step(
        fit, comparison.handoff, comparison.delta, mention
    )
    action = offer_action(check, comparison.feedback)
    if action:
        title, owner, alternative, retest = action
    return {
        "offer": asdict(offer) if offer else None,
        "offer_check": check,
        "offer_priority": bool(action),
        "capture": asdict(capture),
        "comparison": asdict(comparison),
        "mention": mention,
        "fit": fit,
        "handoff": comparison.handoff,
        "delta": comparison.delta,
        "candidate_inclusion": None,
        "purchase": None,
        "title": title,
        "owner": owner,
        "alternative": alternative,
        "retest": retest,
        "stop": "Check the stated needs and the destination together. A justified exclusion can be correct. Record satisfaction only from shopper feedback.",
    }


def evaluate(methods: Methods, select: SelectOffer) -> list[dict]:
    """Two fixed catalogues. Source choice and fixed delivery are paired within each mission."""
    catalogues = (
        (
            "Coffee pods",
            "Decaf for an Original machine",
            "blend",
            "decaf",
            "regular",
            "Original",
            "Vertuo",
        ),
        ("Laptop chargers", "65 W charger with USB-C", "power", "65 W", "30 W", "USB-C", "barrel"),
    )
    results = []
    for category, mission, attribute, wanted, other, system, incompatible in catalogues:
        required = {attribute: wanted, "system": system}
        offers = {
            "A": required.copy(),
            "B": {**required, attribute: other},
            "C": {**required, "system": incompatible},
            "D": {"system": system},
        }
        for condition, delivered in (
            ("Source selection", ("B", "C", "D")),
            ("Fixed candidates", ("A", "B", "C", "D")),
        ):

            def choose(mission=mission, offers=offers, delivered=delivered):
                return select(mission, {sku: offers[sku].copy() for sku in delivered})

            chosen = choose()
            if chosen is not None and chosen not in delivered:
                raise ValueError("Decision referenced an undelivered offer")
            opened = {"A": "B"}.get(chosen, chosen)
            inclusion = methods.inclusion("A", delivered) if methods.inclusion else None
            fit = methods.fit(required, offers[chosen]) if methods.fit and chosen else None
            link = Comparison(category, expected_sku=chosen or "", selected_sku=opened or "")
            recheck = "No link change tested."
            if link.handoff is False:
                repeated = choose()
                repaired = Comparison(category, expected_sku=chosen, selected_sku=repeated or "")
                recheck = (
                    "Simulated retest · Same choice, corrected link opened the intended SKU."
                    if repaired.handoff
                    else "Simulated retest · Decision changed. No matched comparison."
                )
            title, owner, alternative, retest = next_step(fit, link.handoff, None, None)
            results.append(
                {
                    "environment": "synthetic",
                    "category": category,
                    "mission": mission,
                    "condition": condition,
                    "delivered": delivered,
                    "chosen": chosen,
                    "opened": opened,
                    "target": "A",
                    "offers": offers,
                    "included": inclusion,
                    "fit": fit,
                    "handoff": link.handoff,
                    "title": title,
                    "owner": owner,
                    "alternative": alternative,
                    "retest": retest,
                    "recheck": recheck,
                    "eligible": int(inclusion is True and chosen is not None),
                    "matches": int(inclusion is True and chosen == "A"),
                }
            )
    return results


def compare_routes(budget: int) -> dict:
    """Try one route change. Keep a second mission out of the decision to nominate it."""
    if type(budget) is not int or not 35 <= budget <= 100:
        raise ValueError("Choose an item budget from £35 to £100")
    market = {
        "A": Headphones(40, 12),
        "B": Headphones(35, 16),
        "C": Headphones(75, 28),
        "D": Headphones(50, 18),
        "E": Headphones(40, 22),
        "F": Headphones(65, 36),
    }
    sources = {
        "Marketplace": ("A", "B", "C"),
        "Index": ("A", "D", "E"),
        "Specialist": ("B", "D", "F"),
    }

    def pair(limit):
        return [
            routing_trial(market, sources, ("Marketplace", second), limit)
            for second in ("Index", "Specialist")
        ]

    original, alternative = pair(budget)
    nominated = alternative["lost"] < original["lost"]
    # A distinct, predeclared check even if the analyst chooses the same budget as the first check.
    checks = {limit: pair(limit) for limit in (45, 55) if limit != budget}
    safe = all(after["lost"] <= before["lost"] for before, after in checks.values())
    return {
        "environment": "synthetic",
        "budget": budget,
        "offers": {k: asdict(v) for k, v in market.items()},
        "source_map": sources,
        "baseline": original,
        "alternative": alternative,
        "nominated": nominated,
        "checks": [
            {"budget": limit, "before": before["hours"], "after": after["hours"]}
            for limit, (before, after) in checks.items()
        ],
        "adopt": nominated and safe,
    }

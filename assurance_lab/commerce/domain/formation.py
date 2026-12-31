"""Replaceable project triage. A reported handoff is not proof of a purchase."""

from . import amount, market_code

POLICY = "handoff-review/v1"
ROUTES = ("skip", "case", "pattern", "challenge")


def observation(report):
    capture, terms = report["capture"], report["comparison"]
    return {
        "origin": report["acquisition"]["origin"],
        "market": market_code(capture["market"]).upper(),
        **{k: capture[k] for k in ("surface", "question", "captured")},
        **{
            k: terms[k]
            for k in (
                "target",
                "seller",
                "expected_sku",
                "selected_sku",
                "currency",
                "quoted",
                "landed",
                "landing_date",
            )
        },
    }


def signal(row):
    expected, actual = row["expected_sku"], row["selected_sku"]
    if not expected or not actual:
        return None
    if expected != actual:
        return "variant"
    if (
        row["quoted"]
        and row["landed"]
        and row["landing_date"] == row["captured"]
        and amount(row["landed"]) > amount(row["quoted"])
    ):
        return "price"
    return None


def group(row):
    return tuple(
        row[k]
        for k in (
            "origin",
            "surface",
            "market",
            "target",
            "seller",
            "expected_sku",
            "selected_sku",
            "currency",
        )
    ) + (signal(row),)


def decide(snapshot):
    """Input contains one eligible event, its optional predecessor and earlier current cases."""
    row, earlier, old = (snapshot[k] for k in ("event", "earlier", "replaces"))
    kind = signal(row)
    if not kind:
        if old and signal(old):
            return "challenge", None
        return "skip", None
    related = [(key, r) for key, r in earlier.items() if group(row) == group(r)]

    def question(r):
        return " ".join(r["question"].casefold().split())

    def prices(r):
        return tuple(amount(v) if v else None for v in (r["quoted"], r["landed"]))

    if any(
        row["captured"] == r["captured"]
        and question(row) == question(r)
        and prices(row) == prices(r)
        for _, r in related
    ):
        return "skip", None
    if row["seller"].strip() and row["origin"] in ("shopper", "research_probe"):
        for key, r in related:
            if row["captured"] != r["captured"] and question(row) != question(r):
                return "pattern", key
    return "case", None


def draft(snapshot):
    route, partner = decide(snapshot)
    row = snapshot["event"]
    if route == "skip":
        reason = (
            "A matching handoff has already been flagged."
            if signal(row)
            else "No recorded SKU mismatch or higher same-day price for a matching SKU."
        )
        return {"route": route, "reason": reason, "policy": POLICY}
    if route == "challenge":
        statement = "The corrected record no longer establishes the earlier handoff problem."
        reason = "Review decisions that relied on the previous comparison. Missing details cannot establish a fix."
        challenge = "Check the original destination and timestamp against the correction."
    else:
        sku = row["expected_sku"][:120]
        if signal(row) == "variant":
            statement = (
                f"The recorded destination selected {row['selected_sku'][:120]} instead of {sku}."
            )
            reason = "A different variant could fail the shopper’s requirement."
            challenge = "Check the destination at the time of the answer. Was the substitution intentional or an equivalent SKU?"
        else:
            statement = f"For {sku}, the store showed {row['currency']} {row['landed']} on the day the answer quoted {row['quoted']}."
            reason = "The shopper may face a higher price than the answer quoted."
            challenge = (
                "Compare the same seller, quantity, delivery charges and eligibility for discounts."
            )
        if route == "pattern":
            statement = "A possible repeat in this project. " + statement
            reason += " Two questions on different dates show the same type of discrepancy. Check for a shared source."
    return {
        "policy": POLICY,
        "route": route,
        "partner": partner,
        "statement": statement,
        "reason": reason,
        "challenge": challenge,
    }


def review(report, earlier, replaces):
    snapshot = {
        "event": observation(report),
        "earlier": {key: observation(data) for key, data in earlier.items()},
        "replaces": observation(replaces) if replaces else None,
    }
    return draft(snapshot)

"""Select an evidence source for one saved investigation. No provider access."""

import re
from dataclasses import asdict, replace
from datetime import UTC, datetime

from . import Capture, Comparison, OfferSnapshot, check_offer, market_code

SHOP = re.compile(r"[a-z0-9][a-z0-9-]{0,61}[a-z0-9]?\.myshopify\.com")
INPUTS = {
    "store": SHOP,
    "handle": re.compile(r"[a-z0-9][a-z0-9-]{0,199}"),
    "variant_id": re.compile(r"[1-9][0-9]{0,21}"),
    "sku": re.compile(r"[^\x00-\x1f\x7f]{1,128}"),
}


def _day(when):
    return datetime.fromisoformat(when).astimezone(UTC).date().isoformat()


def propose(report, receipts, details, goal, today):
    """Prefer a dated, scoped reference. Ask only for gaps that a lookup can close."""
    if (
        goal not in ("original", "current")
        or not isinstance(details, dict)
        or set(details) - INPUTS.keys()
    ):
        raise ValueError("Choose a supported question and merchant fields.")
    capture, terms = report["capture"], report["comparison"]
    source = report.get("acquisition") or {}
    if not source:
        return {
            "action": "hold",
            "reason": "Record an authorised observation with source and permission details before requesting a lookup.",
        }
    if source.get("permission", "unknown") == "unknown":
        return {
            "action": "hold",
            "reason": "Confirm permission for this answer in Sources using Correct before collecting more evidence.",
        }
    if any(r["status"] == "pending" for r in receipts):
        return {
            "action": "hold",
            "reason": "An earlier request has no confirmed outcome. Review its receipt before another lookup.",
        }
    if any(r["status"] == "denied" and r["plan"]["day"] == today for r in receipts):
        return {
            "action": "hold",
            "reason": "Store access was denied today. Ask the merchant for an authorised export before continuing.",
        }
    if goal == "original":
        if report["handoff"] is False:
            return {
                "action": "request",
                "reason": "The landed SKU differs from the intended SKU. Request the timestamped destination and selected variant. A catalogue read cannot explain the handoff.",
                "allow_current": True,
            }
        if terms["feedback"] in ("mixed", "unsatisfied"):
            return {
                "action": "request",
                "reason": "Ask which need was unmet. Catalogue availability cannot explain the shopper’s experience.",
                "allow_current": True,
            }
    historical = capture["captured"] != today
    reference = source.get("merchant")
    offer = report.get("offer")
    if reference and reference["permission"] == "unknown":
        return {
            "action": "hold",
            "reason": "Confirm the merchant file’s permitted use in Sources using Correct before relying on its identifiers.",
        }
    if (
        reference
        and reference["variant_confirmed"]
        and _day(reference["retrieved"]) == (today if goal == "current" else capture["captured"])
    ):
        return {
            "action": "reuse",
            "reason": "The supplied variant file already covers this date. Verify the exact time and destination with the original record.",
            "allow_current": historical and goal == "original",
        }
    if historical and goal == "original":
        return {
            "action": "request",
            "reason": f"Ask the seller for a dated variant record from {capture['captured']}. A live listing cannot establish earlier terms.",
            "allow_current": True,
        }
    for row in reversed(receipts):
        if row["status"] == "observed" and _day(row["offer"]["retrieved"]) == today:
            return {
                "action": "reuse",
                "reason": "Today’s variant is already recorded here. Check the destination separately if selection is still unknown.",
            }
    country = market_code(capture["market"]).upper()
    if not re.fullmatch("[A-Z]{2}", country):
        return {
            "action": "request",
            "reason": "Confirm a two-letter country code in a corrected observation.",
        }
    # An analyst can supply absent identifiers. Never silently override the source.
    known = {
        "store": terms["seller"].strip().lower(),
        "sku": terms["expected_sku"],
        "variant_id": terms.get("expected_variant", ""),
        "handle": offer["handle"] if offer else "",
    }
    if set(details) & {k for k, v in known.items() if v}:
        raise ValueError("Correct the original observation to change recorded identifiers.")
    for field, value in known.items():
        if value and not INPUTS[field].fullmatch(value):
            return {
                "action": "request",
                "reason": "Confirm the exact Shopify domain, product handle, SKU and numeric variant ID. Use a supplied file for unsupported stores.",
            }
    for field, value in details.items():
        if (
            not isinstance(value, str)
            or not INPUTS[field].fullmatch(value)
            or value.strip() != value
        ):
            raise ValueError(f"Check the merchant {field.replace('_', ' ')}.")
        if offer and field == "variant_id" and value != offer["variant_id"]:
            raise ValueError(
                "This ID conflicts with the supplied variant. Resolve the original record first."
            )
    missing = [k for k, v in known.items() if not v and k not in details]
    if missing:
        return {
            "action": "clarify",
            "missing": missing,
            "reason": "Confirm the exact listing from an independent merchant source. A product name alone can match multiple variants.",
        }
    return {
        "action": "read",
        "goal": goal,
        "day": today,
        "source": "shopify_storefront",
        "policy": "variant-read/v1",
        "supplied_fields": sorted(details),
        "reason": "Check current availability, price and recorded options for this variant. Another AI answer cannot confirm a merchant catalogue entry.",
        "target": {**known, **details, "country": country, "currency": terms["currency"]},
        "max_requests": 1,
        "max_paid_cents": 0,
        "socket_timeout_seconds": 20,
    }


def assess(report, target, offer: OfferSnapshot):
    """Check the returned identity before binding a separate merchant observation."""
    if any(getattr(offer, k) != v for k, v in target.items()):
        raise ValueError("Merchant identity mismatch")
    capture = Capture(**report["capture"])
    terms = replace(
        Comparison(**report["comparison"]),
        seller=target["store"],
        expected_sku=target["sku"],
        expected_variant=target["variant_id"],
    )
    check = check_offer(capture, terms, offer)
    return {"status": "observed", "offer": asdict(offer), "check": check}

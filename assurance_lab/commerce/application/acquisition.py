"""One fixed read. Never delegate transport parameters or retries to a model."""

from ..domain.acquisition import assess
from ..ports import CollectionError, ReadVariant


def collect_variant(report, plan, read: ReadVariant):
    target = plan["target"]
    usage = {"requests": 1}
    try:
        offer = read(target["store"], target["handle"], target["variant_id"], target["country"])
    except CollectionError as error:
        reasons = {
            "timed_out": "The store did not respond in time.",
            "denied": "The store denied access. Confirm permission with the merchant.",
            "unavailable": "No unique listing was returned for this market and variant.",
            "failed": "The store response could not be verified.",
        }
        status = str(error) if str(error) in reasons else "failed"
        return {"status": status, "reason": reasons[status], "usage": usage}
    try:
        return {**assess(report, target, offer), "usage": usage}
    except ValueError:
        return {
            "status": "failed",
            "usage": usage,
            "reason": "The returned listing did not match the approved identifiers, SKU or currency.",
        }

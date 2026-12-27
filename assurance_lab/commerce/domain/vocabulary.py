"""English discovery hints. A related term never establishes equivalence or support."""

GROUPS = (
    ("decaf", "decaffeinated"),
    ("pods", "capsules"),
    ("return", "returns", "refund", "refunds"),
    ("shipping", "delivery", "postage"),
    ("guarantee", "warranty"),
    ("charging", "charger", "charge"),
    ("waterproof", "waterproofing"),
    ("weight", "weighs"),
    ("price", "cost", "costs"),
    ("fits", "fit", "compatible", "compatibility"),
    ("cancellation", "cancel", "cancelling"),
    ("unscented", "fragrance"),
    ("screen", "display"),
    ("repair", "repairs", "servicing"),
)
RELATED = {
    word: tuple(other for other in group if other != word) for group in GROUPS for word in group
}

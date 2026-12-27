"""Planning emphasis only. The planner must still check the selected entitlement."""

RULES = (
    (
        "recommendation_fit",
        r"\b(fit|fits|compatible|suitable|avoid|allergy|budget|under|only|eligibility|works? with|must)\b",
        "The request includes a shopper constraint. Check whether the offer meets it.",
    ),
    (
        "ai_visibility",
        r"\b(mention\w*|appears?|visibility|visible|cited|citations?|shortlist\w*|discovery)\b",
        "The request asks about presence in an answer. Check the wording and aliases.",
    ),
)


EVIDENCE_CHECKS = {
    "bundle_contents": "Inspect the exact pack’s ingredient list for every item. Keep suitability open if any component is unverified.",
    "variant_compatibility": "Compare the selected variant ID with the manufacturer’s compatibility list for the shopper’s exact model.",
    "total_price": "Compare the dated quote with the same seller’s landed price, including delivery, taxes and any promotion terms.",
    "eligibility": "Check the dated terms for this market and variant against each stated eligibility requirement.",
    "answer_visibility": "Collect the exact answer and citations for this request. Check the product wording, aliases and any exclusions.",
    "product_specification": "Compare the shopper’s requirement with the exact variant’s dated specification. Mark missing properties as unknown.",
}

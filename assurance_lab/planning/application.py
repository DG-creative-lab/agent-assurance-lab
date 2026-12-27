"""A stateless, deterministic plan is editable context, never an execution grant."""

from dataclasses import asdict
from datetime import date

from assurance_lab.contracts import Project

from .domain import Request


def draft(project: Project, fields, methods, listing=None):
    req = Request.parse(fields)
    if req.method not in methods:
        raise PermissionError("Method unavailable")
    questions = req.questions(date.today())
    observations = []
    if listing:
        if req.product.casefold() != listing["title"].casefold():
            questions.append(
                "The product name differs from the listing. Confirm the product mapping."
            )
        if not listing["sku"]:
            observations.append(
                "No SKU supplied. Keep the seller and variant ID together. SKU match unknown."
            )
        if req.sku and req.sku != listing["sku"]:
            questions.append("The expected SKU is missing or differs. Which variant is intended?")
        if not listing["available"]:
            observations.append(
                "The supplied listing marks this variant unavailable. Check current stock."
            )
        observations.append(
            "Product data alone cannot establish the audience, suitability or a recommendation."
        )
    scenarios = req.scenarios()
    return {
        "project": asdict(project),
        "method": methods[req.method],
        "inputs": asdict(req),
        "context_status": "Needs review" if questions else "Proposed only",
        "questions": questions[:1] if req.involvement == "guided" else questions,
        "checks": observations,
        "listing": listing,
        "scenarios": scenarios,
        "steps": [
            f"Record the exact answer for {req.market or 'the selected market'} and its source.",
            (
                "Check the shopper’s requirement against independent offer evidence. Verify any exclusion."
                if req.method == "recommendation_fit"
                else "Check wording and aliases. Keep internal consideration unknown without a trace."
            ),
            "Test one change against the original question and a case where the product should be excluded.",
        ],
        "ready": not questions and bool(scenarios),
        "next": "Resolve the open questions"
        if questions
        else "Review each proposed query before recording an answer",
        "boundary": "Draft only. No platform calls, spending, publishing or changes to client policy.",
    }

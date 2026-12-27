"""Independent fact check. No access to model reasoning, ranking or relevance votes."""

import hashlib
import re
from datetime import date
from decimal import Decimal

VERSION = "merchant-check-v2"
LIMIT = 64


def possible_decisions(claim):
    return ("hold", "ask_sku", *(("supported", "contradicted") if claim["value"] else ("found",)))


MONEY = {"price", "shipping_fee"}
FACTS = MONEY | {"return_days", "repair_days", "service_days", "refund_days"}
FIELDS = FACTS | {"record", "product", "market", "sku", "source", "review_by"}


def amount(field, value):
    if field in MONEY:
        if not re.fullmatch(r"[A-Z]{3} [0-9]{1,9}(?:\.[0-9]{1,2})?", value):
            raise ValueError("Enter a currency and amount, such as GBP 49.50.")
        currency, number = value.split()
        return currency, Decimal(number)
    if not re.fullmatch(r"[0-9]{1,5}", value):
        raise ValueError("Enter a whole number of days.")
    return "days", Decimal(value)


def record(body, today):
    """One explicit record per file. Ignore free text, ambiguous fields and stale data."""
    fields = {}
    for line in body.splitlines():
        if not line.strip():
            continue
        key, _, value = line.partition(":")
        key, value = key.strip().lower(), value.strip()
        if (
            key not in FIELDS
            or key in fields
            or not value
            or len(value) > 240
            or not value.isprintable()
        ):
            return None
        fields[key] = value
    if fields.get("record") not in ("merchant", "web") or not all(
        fields.get(k) for k in ("product", "market", "source", "review_by")
    ):
        return None
    try:
        if date.fromisoformat(fields["review_by"]) < today:
            return None
        for key in FACTS.intersection(fields):
            amount(key, fields[key])
    except ValueError:
        return None
    return fields


def validate(claim, count, files, today, *, parse=record):
    """Resolve scope before lookup. Derive the observation blind to the proposed value."""
    if set(claim) != {"product", "market", "sku", "field", "value"} or any(
        not isinstance(v, str) or len(v) > 240 or (v and not v.isprintable())
        for v in claim.values()
    ):
        raise ValueError("Expected a single product claim.")
    claim = {k: v.strip() for k, v in claim.items()}
    field = claim["field"]
    if field not in FACTS:
        raise ValueError("Choose a supported property.")
    checked = 0
    citations = []
    excluded = 0
    dependencies = []

    def result(action, reason, **extra):
        return {
            "action": action,
            "policy": VERSION,
            "dependencies": dependencies,
            "reason": reason,
            "checked": checked,
            "excluded": excluded,
            "citations": citations,
            **extra,
        }

    for key, question in (
        ("product", "Which product should I check?"),
        ("market", "Which market should I use?"),
    ):
        if not claim[key]:
            return result("ask", question, missing=key)
    if count > LIMIT:
        return result(
            "hold", "This project exceeds the 64-file limit. A partial check could miss a conflict."
        )
    variants = set()
    variant_values = set()
    for item in files:
        checked += 1
        row = parse(item["text"], today)
        if not row:
            excluded += 1
            continue
        if field not in row or any(
            row[k].casefold() != claim[k].casefold() for k in ("product", "market")
        ):
            continue
        sku = row.get("sku", "")
        if sku:
            variants.add(sku)
            variant_values.add(amount(field, row[field]))
        if not claim["sku"] or not sku or sku == claim["sku"]:
            dependencies.append([item["id"], hashlib.sha256(item["text"].encode()).hexdigest()])
        if sku and sku != claim["sku"]:
            continue
        citations.append(
            {
                "id": item["id"],
                "name": item["name"],
                "kind": row["record"],
                "source": row["source"],
                "product": row["product"],
                "market": row["market"],
                "sku": sku,
                "review_by": row["review_by"],
                "field": field,
                "value": row[field],
            }
        )
    values = {amount(field, c["value"]) for c in citations}
    # A product-wide record can settle a general question when all variants agree.
    # For an explicit SKU, require its own record and check broader conflicts too.
    if not claim["sku"] and variants and len(values) <= 1 and not variant_values.issubset(values):
        citations.clear()
        return result(
            "ask",
            "Which SKU do you mean? I found variant-specific evidence.",
            missing="sku",
            options=sorted(variants),
        )
    if claim["sku"] and claim["sku"] not in variants:
        citations.clear()
    if not citations:
        return result(
            "hold",
            "No current record covers this exact scope and property. Add a dated merchant record or web capture.",
        )
    if len(values) > 1:
        return result(
            "hold", "Current sources disagree. Review their terms before relying on this claim."
        )
    if not claim["value"]:
        return result("found", "I found a consistent value in the project records.")
    observed = values.pop()
    proposed = amount(field, claim["value"])
    if proposed[0] != observed[0]:
        return result("hold", "The currencies differ. I can’t compare these amounts directly.")
    if proposed == observed:
        return result("supported", "The current records support this claim.")
    return result("contradicted", "The project records give a different value.")

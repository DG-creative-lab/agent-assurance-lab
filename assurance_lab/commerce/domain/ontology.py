"""Scoped identities for reported needs and merchant offers. No inferred consideration."""

import json
from datetime import date
from hashlib import sha256

from . import market_code
from .quality import page, reference_kind, snapshots


def commercial_index(project, investigations, files, today):
    """An analyst explicitly links a current answer to a dated product record."""

    def node(kind, *parts):
        canonical = json.dumps(
            [project.tenant_id, project.project_id, kind, *parts], sort_keys=True, allow_nan=False
        )
        return sha256(canonical.encode()).hexdigest()

    missions = {}
    for item in investigations:
        report = item["data"]
        case = item["id"]
        capture = report["capture"]
        market = market_code(capture["market"]).upper()
        missions[case] = {
            "need": node("need", case),
            "question": capture["question"],
            "requirement": report["comparison"]["required"],
            "response": node("response", case, report),
            "surface": capture["surface"],
            "market": market,
            "captured": capture["captured"],
            "target": report["comparison"]["target"],
            "mention": report["mention"],
            "consideration": "unknown",
            "cited_pages": [
                node("page", market, page(link))
                for link in capture["citations"]
                if reference_kind(link) == "candidate"
            ],
            "origin": report.get("acquisition", {}).get("origin", "unknown"),
        }

    records = {}
    order = {f["id"]: i for i, f in enumerate(files)}
    latest = {}
    # Keep expired rows in the timeline. An expired correction must not resurrect old terms.
    for (market, url), entries in snapshots(files, today, include_expired=True).items():
        for item, fields, body in entries:
            if reference_kind(fields["source"]) != "candidate":
                continue
            identity = item["id"]
            brand, product, variant, seller = (
                fields.get(k, "") for k in ("brand", "product", "variant", "seller")
            )
            captured = date.fromisoformat(fields["captured"])
            deadline = date.fromisoformat(fields["review_by"])
            # A page may switch variant without changing its URL. Preserve query parameters.
            series = (market, url, seller)
            stamp = (captured, order[identity])
            latest.setdefault(series, []).append((stamp, identity))
            if not all(
                x and x.isprintable() and len(x) <= 180 for x in (brand, product, variant, seller)
            ):
                continue
            brand_id = node("brand", brand)
            product_id = node("product", brand_id, product)
            variant_id = node("variant", product_id, variant)
            seller_id = node("seller", seller)
            records[identity] = {
                "file": identity,
                "source": fields["source"],
                "market": market,
                "page_id": node("page", market, url),
                "captured": captured.isoformat(),
                "review_by": deadline.isoformat(),
                "brand": brand,
                "product": product,
                "variant": variant,
                "seller": seller,
                "brand_id": brand_id,
                "product_id": product_id,
                "variant_id": variant_id,
                "seller_id": seller_id,
                "offer": node("offer", variant_id, seller_id, market, url, captured.isoformat()),
                "revision": node("source", identity, item["text"]),
                "body": body,
                "status": "expired" if today > deadline else "current",
            }
    # Walk each page from newest to oldest. A byte-identical duplicate is
    # historical for new decisions, but does not invalidate existing ones.
    incomplete = {
        (market, url): max(entries)
        for (market, url, seller), entries in latest.items()
        if not seller
    }
    for (market, url, seller), timeline in latest.items():
        if not seller:
            continue
        unknown = incomplete.get((market, url))
        versions = sorted(timeline + ([unknown] if unknown else []), reverse=True)
        newest = versions[0][1]
        identical = True
        for _, identity in versions:
            identical = identical and files[order[identity]]["text"] == files[order[newest]]["text"]
            if identity != newest and identity in records:
                record = records[identity]
                if identical and record["status"] != "expired":
                    record.update(status="duplicate", replacement=newest)
                elif not identical:
                    record.update(status="replaced", replacement=newest)
    return {"missions": missions, "offers": records, "as_of": today.isoformat()}


def offer_file(payload, today):
    """Serialize a structured submission into the existing immutable web format."""
    fields = ("brand", "product", "variant", "seller", "market", "source", "captured", "review_by")
    if not isinstance(payload, dict) or set(payload) != set(fields) | {"revision", "body"}:
        raise ValueError("Supply one dated merchant offer.")
    lines = ["Record: web"]
    for field in fields:
        value = payload[field]
        if (
            not isinstance(value, str)
            or not value.strip()
            or not value.isprintable()
            or len(value) > (2000 if field == "source" else 180)
        ):
            raise ValueError("Use a single line for each offer field.")
        lines.append(f"{field.capitalize()}: {value.strip()}")
    body = payload["body"]
    if not isinstance(body, str) or not body.strip():
        raise ValueError("Paste the original merchant passage.")
    market = market_code(payload["market"])
    if not (len(market) == 2 and market.isalpha() and market.isascii()):
        raise ValueError("Use a two-letter market code.")
    if reference_kind(payload["source"]) != "candidate":
        raise ValueError("Use a merchant page.")
    if (
        not date.fromisoformat(payload["captured"])
        <= today
        <= date.fromisoformat(payload["review_by"])
    ):
        raise ValueError("Use an existing capture that is still in review date.")
    name = " ".join(payload[field].strip() for field in ("seller", "product", "variant"))
    name = name.replace("/", "-").replace("\\", "-")[:80]
    return {
        "name": f"{name} {payload['captured']}.txt",
        "text": "\n".join(lines) + "\n\n" + body,
        "revision": payload["revision"],
    }

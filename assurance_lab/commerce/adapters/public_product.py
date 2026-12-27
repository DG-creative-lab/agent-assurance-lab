"""Offline projection of a saved Shopify Ajax Product response. Never visit submitted URLs."""

from datetime import date
from urllib.parse import urlsplit

from ..domain import public_link


def _string(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 500:
        raise ValueError("Missing or invalid product label")
    return value.strip()


# Dated minimal projection, excluding product descriptions and customer data.
ROASTWORKS = {
    "url": "https://www.roastworks.co.uk/products/capsule-taster-trio",
    "observed": "2026-12-24",
    "product": {
        "title": "Taster Trio",
        "handle": "capsule-taster-trio",
        "variants": [
            {
                "id": 55659784634748,
                "title": "Default Title",
                "sku": None,
                "price": 1600,
                "available": True,
            }
        ],
    },
}


def inspect_product(payload):
    if payload == {"example": "roastworks"}:
        payload = ROASTWORKS
    if not isinstance(payload, dict) or set(payload) != {"url", "observed", "product"}:
        raise ValueError("Supply a dated public product export and page URL")
    source = urlsplit(public_link(payload["url"]))
    if (
        source.query
        or source.fragment
        or source.port
        or source.hostname.endswith((".mock.shop", ".localhost"))
        or source.hostname in ("mock.shop", "localhost")
    ):
        raise ValueError("Use the public product URL without parameters")
    observed = date.fromisoformat(payload["observed"])
    if observed > date.today():
        raise ValueError("Use the observation date")
    data = payload["product"]
    if not isinstance(data, dict) or "environment" in data or "format" in data:
        raise ValueError("Expected a public Shopify product response")
    handle = _string(data["handle"])
    if "/" in handle or not source.path.rstrip("/").endswith("/products/" + handle):
        raise ValueError("The product handle does not match the supplied page")
    variants = data["variants"]
    if not isinstance(variants, list) or not 1 <= len(variants) <= 250:
        raise ValueError("Expected between 1 and 250 returned variants")
    result = []
    ids = set()
    for v in variants:
        key = v["id"]
        if type(key) is not int or not 0 < key <= 9007199254740991 or key in ids:
            raise ValueError("Use unique, browser-safe numeric variant IDs")
        ids.add(key)
        if type(v["available"]) is not bool or type(v["price"]) is not int or v["price"] < 0:
            raise ValueError("Invalid availability or price")
        sku = v["sku"]
        result.append(
            {
                "id": str(key),
                "variant": _string(v["title"]),
                "available": v["available"],
                "sku": _string(sku) if sku is not None and sku != "" else None,
                "raw_price": v["price"],
            }
        )
    return {
        "source": source.geturl(),
        "seller": source.hostname,
        "title": _string(data["title"]),
        "observed": observed.isoformat(),
        "variants": result,
        "currency": None,
    }

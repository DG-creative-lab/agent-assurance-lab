"""Collect one exact variant via the public Shopify Storefront API. No checkout or retries."""

import argparse
import json
import re
from dataclasses import asdict
from datetime import UTC, datetime
from http.client import HTTPException, HTTPSConnection

from ..domain import OfferSnapshot
from ..domain.acquisition import SHOP
from ..ports import CollectionError

QUERY = """
query Offer($handle: String!, $country: CountryCode!) @inContext(country: $country) {
  localization { country { isoCode } }
  product(handle: $handle) {
    title handle
    variants(first: 100) {
      nodes {
        id sku availableForSale
        selectedOptions { name value }
        price { amount currencyCode }
      }
    }
  }
}
"""
FORMAT = "shopify-storefront/2026-10"


def _host(store):
    if not SHOP.fullmatch(store):
        raise ValueError("Supply the merchant's myshopify.com domain")
    return store


def read_snapshot(data):
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        raise ValueError("Use the Shopify connector's variant file")
    if data.get("environment") != "merchant":
        raise ValueError("Demo and synthetic catalogues cannot support an investigation")
    offer = OfferSnapshot(**data["offer"])
    _host(offer.store)
    return offer


class _Denied(ValueError):
    pass


class _Unavailable(ValueError):
    pass


def read_public_variant(store, handle, variant_id, country):
    """Only the fixed merchant endpoint is available to the project workflow."""
    try:
        _host(store)
        return read_snapshot(fetch(store, handle, variant_id, country))
    except TimeoutError:
        raise CollectionError("timed_out") from None
    except _Denied:
        raise CollectionError("denied") from None
    except _Unavailable:
        raise CollectionError("unavailable") from None
    except (
        OSError,
        HTTPException,
        KeyError,
        ValueError,
        AttributeError,
        TypeError,
        RecursionError,
        OverflowError,
        IndexError,
    ):
        raise CollectionError("failed") from None


def fetch(store, handle, variant_id, country):
    demo = store == "mock.shop"
    if not demo:
        _host(store)
    if not re.fullmatch("[A-Z]{2}", country) or not re.fullmatch("[1-9][0-9]{0,21}", variant_id):
        raise ValueError("Use a two-letter country code and numeric Shopify variant ID")
    connection = HTTPSConnection(store, timeout=20)
    try:
        connection.request(
            "POST",
            "/api" if demo else "/api/2026-10/graphql.json",
            body=json.dumps({"query": QUERY, "variables": {"handle": handle, "country": country}}),
            headers={"Content-Type": "application/json"},
        )
        response = connection.getresponse()
        if response.status in (401, 403):
            raise _Denied("Storefront access denied")
        if response.status == 404:
            raise _Unavailable("Storefront unavailable")
        if response.status != 200:
            raise ValueError(f"Shopify returned HTTP {response.status}")
        body = response.read(2_000_001)
        if len(body) > 2_000_000:
            raise ValueError("Storefront response exceeds size limit")
        document = json.loads(body)
    finally:
        connection.close()
    if document.get("errors"):
        raise ValueError("Shopify could not return a complete result")
    data = document["data"]
    if data["localization"]["country"]["isoCode"] != country:
        raise ValueError("Shopify returned a different market")
    product = data["product"]
    if not product or product["handle"] != handle:
        raise _Unavailable("Requested product unavailable")
    matches = [
        v
        for v in product["variants"]["nodes"]
        if v["id"] == "gid://shopify/ProductVariant/" + variant_id
    ]
    if len(matches) != 1:
        raise _Unavailable("No unique match in the first 100 variants. Availability is unknown")
    v = matches[0]
    options = {p["name"]: p["value"] for p in v["selectedOptions"]}
    if len(options) != len(v["selectedOptions"]):
        raise ValueError("Ambiguous variant options")
    offer = OfferSnapshot(
        store=store,
        country=country,
        retrieved=datetime.now(UTC).isoformat(),
        handle=handle,
        title=product["title"],
        variant_id=variant_id,
        sku=v["sku"] or "",
        available=v["availableForSale"],
        options=options,
        price=v["price"]["amount"],
        currency=v["price"]["currencyCode"],
    )
    return {
        "format": FORMAT,
        "environment": "synthetic" if demo else "merchant",
        "offer": asdict(offer),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("store", "handle", "variant_id", "country"):
        parser.add_argument(key)
    args = parser.parse_args()
    try:
        print(json.dumps(fetch(args.store, args.handle, args.variant_id, args.country)))
    except (OSError, KeyError, ValueError, AttributeError, TypeError) as exc:
        parser.error(f"No usable Shopify snapshot. {exc}")


if __name__ == "__main__":
    main()

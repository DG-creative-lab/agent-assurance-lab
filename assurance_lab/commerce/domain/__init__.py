"""Observations describe an answer and a landing page, never a sale."""

import re
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from urllib.parse import urlsplit


def public_link(url: str) -> str:
    # Links are for human inspection only. The server never follows an imported URL.
    parts = urlsplit(url)
    if (
        parts.scheme != "https"
        or not parts.hostname
        or parts.port == 0
        or not url.isprintable()
        or parts.username is not None
        or any(c.isspace() for c in url)
        or "\\" in url
    ):
        raise ValueError("Use a public HTTPS link without credentials")
    return url


def amount(text: str) -> Decimal:
    if not re.fullmatch(r"[0-9]{1,9}(?:\.[0-9]{1,2})?", text):
        raise ValueError("Use a non-negative price with up to two decimal places")
    return Decimal(text)


@dataclass(frozen=True, slots=True)
class Capture:
    surface: str
    source: str
    captured: str
    market: str
    question: str
    answer: str
    citations: tuple[str, ...] = ()
    model: str = ""
    reference: str = ""
    context: str = ""
    source_time: str = ""

    def __post_init__(self):
        for value in (
            self.surface,
            self.source,
            self.captured,
            self.market,
            self.question,
            self.answer,
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Add the source, date, market, question and visible answer")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", self.captured):
            raise ValueError("Use YYYY-MM-DD for the capture date")
        if date.fromisoformat(self.captured) > date.today():
            raise ValueError("A capture cannot be in the future")
        for url in self.citations:
            public_link(url)


@dataclass(frozen=True, slots=True)
class Comparison:
    target: str
    required: str = ""
    offered: str = ""
    expected_sku: str = ""
    selected_sku: str = ""
    currency: str = "GBP"
    quoted: str = ""
    landed: str = ""
    destination: str = ""
    landing_date: str = ""
    seller: str = ""
    option: str = ""
    ceiling: str = ""
    feedback: str = ""
    change: str = ""
    expected_variant: str = ""

    def __post_init__(self):
        if not self.target.strip():
            raise ValueError("Name the product or brand to check")
        if self.currency not in {"GBP", "USD", "EUR"}:
            raise ValueError("Select a supported currency")
        if self.option and not self.required:
            raise ValueError("Add the shopper's required option value from the question")
        if self.feedback not in {"", "satisfied", "unsatisfied", "mixed"}:
            raise ValueError("Choose a shopper feedback response")
        for value in (self.quoted, self.landed, self.ceiling):
            if value:
                amount(value)
        if self.destination:
            public_link(self.destination)
        if self.landing_date and date.fromisoformat(self.landing_date) > date.today():
            raise ValueError("The page observation cannot be in the future")

    @property
    def delta(self) -> str | None:
        if not self.quoted or not self.landed:
            return None
        return f"{amount(self.landed) - amount(self.quoted):.2f}"

    @property
    def handoff(self) -> bool | None:
        if not (self.expected_sku and self.selected_sku):
            return None
        return self.expected_sku == self.selected_sku

    def check_excerpts(self, capture: Capture) -> None:
        if self.required and self.required.casefold() not in capture.question.casefold():
            raise ValueError("The required wording must appear in the question")
        if self.offered and self.offered.casefold() not in capture.answer.casefold():
            raise ValueError("The reported wording must appear in the answer")
        for stated, text, label in (
            (self.quoted, capture.answer, "quote in the answer"),
            (self.ceiling, capture.question, "item budget in the question"),
        ):
            if not stated:
                continue
            symbol = {"GBP": "£", "USD": r"\$", "EUR": "€"}[self.currency]
            prices = re.findall(
                rf"(?:{symbol}|{self.currency})\s*(\d+(?:\.\d+)?)(?![\w,]|\.\d)",
                re.sub(r"(?<=\d),(?=\d{3}\b)", "", text),
                flags=re.IGNORECASE,
            )
            if not any(Decimal(price) == amount(stated) for price in prices):
                raise ValueError(f"Include the amount and currency for the {label}, e.g. £12.50")


def next_step(fit: bool | None, handoff: bool | None, delta: str | None, mention: bool | None):
    if fit is False:
        return (
            "Check the recommendation",
            "Catalogue team",
            "Compare the two excerpts against the product specification. Different wording can describe the same feature.",
            "Repeat the request with the requirement unchanged. Confirm the recommended variant meets it.",
        )
    if handoff is False:
        return (
            "Check the selected variant",
            "Storefront team",
            "The identifiers differ. A default selection or a redirect could have changed the variant.",
            "Open the same link in a fresh session. Confirm the intended seller and SKU are selected.",
        )
    if delta is not None and Decimal(delta):
        return (
            "Check the price gap",
            "Merchandising team",
            "A different configuration, an expired offer or a price update could explain the gap.",
            "Repeat the same request and open the link immediately. Compare seller, SKU, market and price at the same time.",
        )
    if mention is False:
        return (
            "Review the visible wording",
            "Research team",
            "The product may have been unsuitable or named differently. Check the shopper’s needs before pursuing a mention.",
            "Check aliases and repeat the same prompt in the same market. Keep the full answer and citations.",
        )
    return (
        "Confirm the handoff",
        "Commerce team",
        "Matching excerpts alone cannot establish which variant a shopper received.",
        "Capture the same offer and landing page together. Check the variant identifier and displayed price.",
    )


@dataclass(frozen=True, slots=True)
class OfferSnapshot:
    """A catalogue observation for one exact variant. Never proof of the shopper's selection."""

    store: str
    country: str
    retrieved: str
    handle: str
    title: str
    variant_id: str
    sku: str
    available: bool
    options: dict[str, str]
    price: str
    currency: str

    def __post_init__(self):
        for value in (
            self.store,
            self.handle,
            self.title,
            self.variant_id,
            self.country,
            self.currency,
        ):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Missing Shopify variant details")
        if not re.fullmatch("[A-Z]{2}", self.country):
            raise ValueError("Use a two-letter country code")
        if (
            not self.variant_id.isascii()
            or not self.variant_id.isdecimal()
            or not isinstance(self.sku, str)
        ):
            raise ValueError("Invalid Shopify identifier")
        if (
            type(self.available) is not bool
            or not isinstance(self.options, dict)
            or any(
                not isinstance(v, str) or not v.strip()
                for pair in self.options.items()
                for v in pair
            )
        ):
            raise ValueError("Invalid Shopify availability or options")
        amount(self.price)
        when = datetime.fromisoformat(self.retrieved)
        if when.tzinfo is None or when > datetime.now(UTC):
            raise ValueError("Expected a dated Shopify observation with time zone")


def market_code(value: str) -> str:
    market = {"uk": "gb", "united kingdom": "gb", "united states": "us", "canada": "ca"}
    country = value.strip().casefold()
    return market.get(country, country)


def check_offer(capture: Capture, comparison: Comparison, offer: OfferSnapshot) -> dict:
    """Match independent observations before checking only the stated constraints."""
    if (
        market_code(capture.market) != offer.country.lower()
        or comparison.currency != offer.currency
    ):
        raise ValueError("Check the market and currency against the Shopify file")
    if comparison.seller.lower() != offer.store:
        raise ValueError("Enter the Shopify domain as the seller to confirm the store")
    if not offer.sku or comparison.expected_sku != offer.sku:
        raise ValueError("A matching, non-empty intended SKU is needed to link this variant")
    if comparison.expected_variant and comparison.expected_variant != offer.variant_id:
        raise ValueError("The intended variant ID differs from the Shopify file.")
    same_day = (
        datetime.fromisoformat(offer.retrieved).astimezone(UTC).date().isoformat()
        == capture.captured
    )
    option = None
    if comparison.option:
        value = offer.options.get(comparison.option)
        if value:
            option = value.casefold() == comparison.required.casefold()
    budget = amount(offer.price) <= amount(comparison.ceiling) if comparison.ceiling else None
    checks = [offer.available]
    if comparison.required:
        checks.append(option)
    if comparison.ceiling:
        checks.append(budget)
    result = None
    if same_day and len(checks) > 1:
        if False in checks:
            result = False
        elif None not in checks:
            result = True
    return {"same_day": same_day, "option": option, "budget": budget, "meets": result}


def offer_action(check, feedback):
    if feedback in {"mixed", "unsatisfied"} and (not check or check["meets"] is not False):
        return (
            "Investigate the shopper’s feedback",
            "Customer research team",
            "The recorded checks may miss a need that mattered to the shopper. Their feedback cannot identify the cause alone.",
            "Clarify the unmet need, then test one change against the original request and gather fresh feedback.",
        )
    if not check:
        return None
    if not check["same_day"]:
        return (
            "Match the observation dates",
            "Research team",
            "The catalogue and the answer were observed on different dates. The offer may have changed.",
            "Capture the answer and the exact variant together in the same market.",
        )
    if check["meets"] is False:
        return (
            "Review the offer against the request",
            "Merchandising team",
            "The intended offer fails a recorded check. A different recommendation or a clarification may serve the buyer better.",
            "Keep the request fixed. Check a suitable alternative or a justified decision to recommend nothing.",
        )
    if check["meets"] is None:
        return (
            "Check the missing requirement",
            "Research team",
            "An available listing alone cannot establish suitability.",
            "Confirm the required option or item budget with the shopper and collect its catalogue value.",
        )
    return None


@dataclass(frozen=True, slots=True)
class Headphones:
    price: int
    hours: int


def longest_affordable(options: dict[str, Headphones], budget: int):
    affordable = [key for key, item in options.items() if item.price <= budget]
    return affordable, max(affordable, key=lambda key: options[key].hours, default=None)


def routing_trial(
    offers: dict[str, Headphones],
    sources: dict[str, tuple[str, ...]],
    route: tuple[str, ...],
    budget: int,
) -> dict:
    """Exhaustive synthetic sources. Perfect selection among delivered, affordable offers."""
    delivered = sorted({key for source in route for key in sources[source]})
    retained, choice = longest_affordable({key: offers[key] for key in delivered}, budget)
    # Only the evaluator gets the reference market.
    feasible, best = longest_affordable(offers, budget)
    return {
        "sources": route,
        "delivered": delivered,
        "feasible": feasible,
        "retained": retained,
        "choice": choice,
        "best": best,
        "hours": offers[choice].hours if choice else None,
        "lost": offers[best].hours - offers[choice].hours if best and choice else None,
    }

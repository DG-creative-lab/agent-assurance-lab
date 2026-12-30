"""Offline shadow check. A page match can warrant attention, never a new verdict."""

import hashlib
import re
from datetime import date
from urllib.parse import urlsplit

from . import claim_change, market_code
from .quality import page, reference_kind, snapshots

BASELINE = "source-change/v1"
POLICY = "source-change/v2"
# A hint for the review inbox only. Never change page identity, a saved link or a verdict.
_GOOGLE_UK = re.compile(r"googsrc=ai-uk(?:&srsltid=[a-zA-Z0-9_-]{1,512})?")


def _routes(captures, market, url, discovery):
    exact, hints = [], []
    allow_hint = discovery and market == "GB" and not url[2]
    for key, capture in captures.items():
        if market_code(capture["market"]).upper() != market:
            continue
        hint = False
        for link in capture["citations"]:
            if reference_kind(link) != "candidate":
                continue
            cited = page(link)
            if cited == url:
                exact.append(key)
                break
            if allow_hint and cited[:2] == url[:2] and _GOOGLE_UK.fullmatch(urlsplit(link).query):
                hint = True
        else:
            if hint:
                hints.append(key)
    return exact, hints


def match_source(files, incoming, captures, today, bindings=(), *, discovery=True):
    current = snapshots([incoming], today)
    if not current:
        return {"outcome": "ineligible", "cases": []}
    (market, url), entries = next(iter(current.items()))
    _, meta, body = entries[0]
    series = hashlib.sha256(repr((market, url, meta["product"].casefold())).encode()).hexdigest()
    evidence = {
        "series": series,
        "captured": meta["captured"],
        "product": meta["product"],
        "market": market,
    }
    exact, hints = _routes(captures, market, url, discovery)
    matches = exact + hints
    if hints:
        evidence["discovery_only"] = hints
    if not matches:
        return dict(evidence, outcome="unmatched", cases=[])
    prior = [
        entry
        for entry in snapshots(files, today).get((market, url), [])
        if entry[1]["product"].casefold() == meta["product"].casefold()
    ]
    if not prior:
        return dict(evidence, outcome="first", cases=matches)
    latest = max(date.fromisoformat(info["captured"]) for _, info, _ in prior)
    item, _, previous = next(
        entry for entry in reversed(prior) if date.fromisoformat(entry[1]["captured"]) == latest
    )
    if date.fromisoformat(meta["captured"]) < latest:
        outcome = "older"
    elif body.split() == previous.split():
        outcome = "duplicate"
    else:
        outcome = "changed"
    if outcome == "changed":
        relevant = {key: captures[key] for key in exact}
        evidence["claim_policy"] = claim_change.VERSION
        evidence["impacts"] = claim_change.impacts(
            bindings, relevant, prior, body, meta["product"], item["id"]
        )
    return dict(evidence, outcome=outcome, cases=matches, previous=item["id"])


def eligible_sources(files, today):
    return {item["id"] for entries in snapshots(files, today).values() for item, _, _ in entries}


class SourceMonitor:
    def __init__(self, today, *, discovery=True):
        self.today = today
        self.discovery = discovery

    def check(self, files, incoming, captures, bindings):
        result = match_source(
            files, incoming, captures, self.today, bindings, discovery=self.discovery
        )
        return {"policy": POLICY if self.discovery else BASELINE, **result}

    def eligible(self, files):
        return eligible_sources(files, self.today)

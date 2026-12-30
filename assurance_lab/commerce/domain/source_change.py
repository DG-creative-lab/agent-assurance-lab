"""Offline shadow check. A page match can warrant attention, never a new verdict."""

import hashlib
from datetime import date

from . import claim_change, market_code
from .quality import page, reference_kind, snapshots

POLICY = "source-change/v1"


def match_source(files, incoming, captures, today, bindings=()):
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
    matches = [
        key
        for key, capture in captures.items()
        if market_code(capture["market"]).upper() == market
        and any(
            reference_kind(link) == "candidate" and page(link) == url
            for link in capture["citations"]
        )
    ]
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
        relevant = {key: captures[key] for key in matches}
        evidence["claim_policy"] = claim_change.VERSION
        evidence["impacts"] = claim_change.impacts(
            bindings, relevant, prior, body, meta["product"], item["id"]
        )
    return dict(evidence, outcome=outcome, cases=matches, previous=item["id"])


def eligible_sources(files, today):
    return {item["id"] for entries in snapshots(files, today).values() for item, _, _ in entries}


class SourceMonitor:
    def __init__(self, today):
        self.today = today

    def check(self, files, incoming, captures, bindings):
        return {"policy": POLICY, **match_source(files, incoming, captures, self.today, bindings)}

    def eligible(self, files):
        return eligible_sources(files, self.today)

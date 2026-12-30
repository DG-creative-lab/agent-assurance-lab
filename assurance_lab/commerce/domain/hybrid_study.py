"""Diagnostic only. The operating validator never sees the panel or answer key."""

from math import ceil

from . import claim_change
from .challenges import fingerprint


def panel(prices, contrasts):
    """Only single, previously supported claims on the same page enter this experiment."""
    rows = []

    def add(kind, family, product, claim, note, changed):
        rows.append(
            {
                "id": len(rows) + 1,
                "kind": kind,
                "family": family,
                "input": {
                    "market": "GB",
                    "product": product,
                    "claim": claim,
                    "previous": claim,
                    "latest": note,
                },
                "expected": "review" if changed else "watch",
            }
        )

    if prices["policy"] != claim_change.VERSION:
        raise ValueError("Different price policy")
    for p in prices["products"]:
        for t in p["trials"]:
            add("prices", t["style"], p["product"], p["claim"], t["note"], t["changed"])
    for family, product, claim, steady, changed in contrasts:
        add("fictional", family, product, claim, steady, False)
        add("fictional", family, product, claim, changed, True)
    return rows


def baseline(evidence):
    """Replay one eligible exact binding through the existing source policy."""
    url = "https://example.org/saved"
    binding = {
        "ref": ["citation_reviews", 0],
        "case": "case",
        "citation": url,
        "file": "first",
        "claim": evidence["claim"],
        "quote": evidence["previous"],
        "verdict": "supports",
    }
    capture = {"citations": [url], "surface": "Replay", "answer": evidence["claim"]}
    prior = [({"id": "first"}, {"source": url}, evidence["previous"])]
    impact = claim_change.impacts(
        [binding], {"case": capture}, prior, evidence["latest"], evidence["product"], "first"
    )["case"]
    return impact


CORPUS = "d11d7dfe55af7ba5ce7f52d9a9af52da89acae11736e9bdd31815b671e3535b4"
RECORDING = "a927a7b1a695ae8d3c6caf05d867727b659456461092fcbebeda4e9cc98ca382"
ARMS = ("minimal", "skill")


def schedule(rows):
    if len(rows) != 56 or fingerprint(rows) != CORPUS:
        raise ValueError("Unexpected comparison panel")
    for i, row in enumerate(rows):
        for j, arm in enumerate(ARMS if i % 4 in (0, 3) else reversed(ARMS)):
            yield {"request": 2 * i + j + 1, "id": row["id"], "arm": arm}, row["input"].copy()


def _summary(rows, arm, calls):
    selected = [c for c in rows if c["decisions"][arm] == "review"]
    positives = sum(c["expected"] == "review" for c in rows)
    hits = sum(c["expected"] == "review" for c in selected)
    used = [
        calls[c["id"], arm.removeprefix("hybrid_")]
        for c in rows
        if arm != "rules" and (not arm.startswith("hybrid_") or c["deferred"])
    ]
    return {
        "n": len(rows),
        "review": len(selected),
        "hits": hits,
        "missed": positives - hits,
        "extra": len(selected) - hits,
        "precision": round(hits / len(selected), 4) if selected else None,
        "recall": round(hits / positives, 4) if positives else None,
        "requests": len(used),
        "uncertain": sum(c["result"]["verdict"] == "uncertain" for c in used),
        "failed": sum(c["result"]["verdict"] == "failed" for c in used),
        "input_tokens": sum(c["input_tokens"] for c in used),
        "output_tokens": sum(c["output_tokens"] for c in used),
        "p95_ms": sorted(c["ms"] for c in used)[ceil(0.95 * len(used)) - 1] if used else None,
    }


def score(cases, calls):
    scores = {
        group: {
            arm: _summary(rows, arm, calls)
            for arm in ("rules", *ARMS, "hybrid_minimal", "hybrid_skill")
        }
        for group, rows in (
            ("all", cases),
            ("prices", [c for c in cases if c["kind"] == "prices"]),
            ("fictional", [c for c in cases if c["kind"] == "fictional"]),
            ("deferred", [c for c in cases if c["deferred"]]),
        )
    }
    # Post-hoc sensitivity check. Ask the short-prompt model about apparent value changes too.
    alternative = []
    for case in cases:
        delegate = case["deferred"] or case["rule"] == "value_changed"
        decisions = case["decisions"]
        choice = decisions["minimal"] if delegate else decisions["rules"]
        alternative.append({**case, "deferred": delegate, "decisions": {"hybrid_minimal": choice}})
    scores["exploratory"] = {
        "without_value_shortcut": _summary(alternative, "hybrid_minimal", calls)
    }
    return scores

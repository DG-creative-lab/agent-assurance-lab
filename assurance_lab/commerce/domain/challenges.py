"""Fixed diagnostic families. A family stays together and never qualifies a release."""

import json
from collections import Counter
from hashlib import sha256

KINDS = {"merchant": 7, "fictional": 10, "control": 3}
LABELS = {"supports", "contradicts", "insufficient"}
SIZE = 60
CORPUS = "76c764746d4e472cde0ff05f49fd410eb5952e2992c283a956f4b696fae313c9"


def fingerprint(value):
    return sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def expand(data, merchants):
    """Resolve a frozen panel against the original saved notes and validate its contrasts."""
    if (data["version"], data["market"], data["captured"]) != (
        "reader-challenges/v1",
        "GB",
        "2026-12-28",
    ):
        raise ValueError("Unexpected challenge protocol.")
    groups = data["groups"]
    if Counter(g["kind"] for g in groups) != KINDS or len({g["id"] for g in groups}) != len(groups):
        raise ValueError("Missing or duplicate family.")
    rows = []
    for g in groups:
        merchant = g["kind"] == "merchant"
        if merchant:
            ref = g["source"]
            if not any(
                c["product"] == g["product"]
                and all(ref[k] == c[k] for k in ("q", "repeat", "channel"))
                and any(
                    s["passage"] == g["passage"]
                    and all(s[k] == ref[k] for k in ("file", "source", "cited"))
                    for s in c["sources"]
                )
                for c in merchants
            ):
                raise ValueError("Merchant provenance mismatch.")
        elif "source" in g:
            raise ValueError("Fictional cases cannot claim a source.")
        fixed, varied = ("passage", "claim") if merchant else ("claim", "passage")
        labels = {v["expected"] for v in g["variants"]}
        if len(g["variants"]) != 3 or (
            len(labels) != 1 if g["kind"] == "control" else labels != LABELS
        ):
            raise ValueError("Invalid expected relationship.")
        for v in g["variants"]:
            if set(v) != {varied, "expected", "why", "anchors", "id"} or not v["why"].strip():
                raise ValueError("Invalid variant.")
            evidence = {
                "product": g["product"],
                "market": data["market"],
                "captured": data["captured"],
                fixed: g[fixed],
                varied: v[varied],
            }
            if (
                not all(s.strip() for s in evidence.values())
                or len(evidence["passage"]) > 8000
                or len(evidence["claim"]) > 1000
            ):
                raise ValueError("Invalid reader input.")
            if bool(v["anchors"]) != (v["expected"] != "insufficient") or any(
                not part.strip() or part not in evidence["passage"] for part in v["anchors"]
            ):
                raise ValueError("Missing evidence anchor.")
            if v["id"] != fingerprint(evidence)[:16]:
                raise ValueError("Challenge ID changed.")
            rows.append(
                {
                    "id": v["id"],
                    "input": evidence,
                    "family": g["id"],
                    "kind": g["kind"],
                    "expected": v["expected"],
                    "anchors": v["anchors"],
                }
            )
    if (
        len(rows) != SIZE
        or len({r["id"] for r in rows}) != SIZE
        or Counter(r["expected"] for r in rows) != {label: 20 for label in LABELS}
    ):
        raise ValueError("Unbalanced or repeated challenge.")
    return sorted(rows, key=lambda row: row["id"])


def blind(rows):
    return [{"id": r["id"], "input": r["input"].copy()} for r in rows]


def review_packet(rows):
    """For a human who hasn't seen the key. Keep related examples separated."""
    return {
        "corpus": fingerprint(rows),
        "reviewer": "",
        "cases": [{**case, "verdict": "", "quote": "", "rationale": ""} for case in blind(rows)],
    }


def votes(rows, packet, *, final=False):
    if (
        set(packet) != {"corpus", "reviewer", "cases"}
        or packet["corpus"] != fingerprint(rows)
        or not packet["reviewer"].strip()
    ):
        raise ValueError("Missing reviewer or changed challenge set.")
    answers = {}
    for row, vote in zip(rows, packet["cases"], strict=True):
        if (
            set(vote) != {"id", "input", "verdict", "quote", "rationale"}
            or vote["id"] != row["id"]
            or vote["input"] != row["input"]
        ):
            raise ValueError("Case identity or evidence changed.")
        label, quote = vote["verdict"], vote["quote"]
        abstained = label == "insufficient" or (final and label == "unresolved")
        if (
            (label not in LABELS and not abstained)
            or not vote["rationale"].strip()
            or not isinstance(quote, str)
            or quote not in row["input"]["passage"]
            or (abstained and quote)
            or (not abstained and not quote.strip())
        ):
            raise ValueError("Complete the verdict, rationale and required exact quote.")
        answers[row["id"]] = label
    return answers


def require_distinct(*packets):
    names = {packet["reviewer"].strip().casefold() for packet in packets}
    if len(names) != len(packets):
        raise ValueError("Use distinct reviewers and adjudicator.")


def compare_reviews(rows, first, second):
    """Report disputes separately. No averaging, updates or silent exclusions."""

    a, b = votes(rows, first), votes(rows, second)
    require_distinct(first, second)
    result = {"both_match": [], "both_challenge": [], "disputed": []}
    for row in rows:
        key = row["id"]
        group = (
            "disputed"
            if a[key] != b[key]
            else "both_match"
            if a[key] == row["expected"]
            else "both_challenge"
        )
        result[group].append(key)
    return result

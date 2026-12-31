"""A display and scoring projection. A reference is never itself a finding."""

import re
from datetime import date
from urllib.parse import unquote, urlsplit

from . import market_code, public_link

VERSION = "citation-review/v1"
GOOGLE = {"Google AI Overview", "Google AI Mode"}
VIEWER = "Go to product viewer dialogue for this item."
MARKERS = (VIEWER, "[Highlight start]", "[Highlight end]")


def scoring_text(surface, answer):
    if surface not in GOOGLE or not any(marker in answer for marker in MARKERS):
        return answer
    for marker in MARKERS:
        answer = answer.replace(marker, " ")
    return "\n".join(
        re.sub(r" +([.,!?;:])", r"\1", re.sub(r"[ \t]+", " ", line.strip()))
        for line in answer.splitlines()
    ).strip()


def reference_kind(url):
    parts = urlsplit(public_link(url))
    host = parts.hostname.lower().rstrip(".")
    path = unquote(parts.path).rstrip("/").lower()
    if re.search(r"(^|\.)google\.(?:[a-z]{2,}|co\.[a-z]{2}|com\.[a-z]{2})$", host) and (
        path in {"/search", "/url", "/imgres"} or path.startswith("/shopping")
    ):
        return "navigation"
    if re.search(r"(^|[.-])(?:staging|localhost|internal|dev|test)([.-]|$)", host):
        return "nonproduction"
    return "candidate"


def page(url):
    """Ignore fragments and UTM tags only. Preserve variant and other query parameters."""
    parts = urlsplit(public_link(url))
    query = "&".join(k for k in parts.query.split("&") if not k.lower().startswith("utm_"))
    return parts.netloc.lower(), parts.path, query


def snapshots(files, today, *, include_expired=False):
    """Index dated, project-supplied page text. No network access or URL following."""
    index = {}
    for item in files:
        header, sep, passage = item["text"].replace("\r\n", "\n").partition("\n\n")
        if not sep or not passage.strip() or len(header) > 5000:
            continue
        fields = {}
        for line in header.splitlines():
            k, _, v = line.partition(":")
            k = k.strip().lower()
            if k in fields or not v.strip():
                break
            fields[k] = v.strip()
        else:
            if fields.get("record") != "web" or not fields.get("product"):
                continue
            try:
                captured = date.fromisoformat(fields["captured"])
                deadline = date.fromisoformat(fields["review_by"])
                if (
                    captured > today
                    or captured > deadline
                    or (not include_expired and today > deadline)
                ):
                    continue
                key = (market_code(fields["market"]).upper(), page(fields["source"]))
            except (ValueError, KeyError, UnicodeError):
                continue
            index.setdefault(key, []).append((item, fields, passage))
    return index


def inspect(capture, index):
    answer = capture["answer"]
    clean = scoring_text(capture["surface"], answer)
    sources = []
    for url in capture["citations"]:
        kind = reference_kind(url)
        matches = (
            index.get((market_code(capture["market"]).upper(), page(url)), [])
            if kind == "candidate"
            else []
        )
        sources.append({"kind": kind, "files": [item["id"] for item, _, _ in matches]})
    return {
        "policy": VERSION,
        "clean": clean if clean != answer else None,
        "sources": sources,
    }


def check_citation(capture, files, fields, today):
    """Bind the human verdict to exact excerpts. Never infer entailment from overlap."""
    if not isinstance(fields, dict) or set(fields) != {
        "claim",
        "citation",
        "file",
        "quote",
        "verdict",
    }:
        raise ValueError("Expected one claim and source review.")
    _, meta, passage, claim = select_source(capture, files, fields, today)
    quote = fields["quote"].strip()
    if fields["verdict"] not in {"supports", "contradicts", "insufficient"}:
        raise ValueError("Choose a review outcome.")
    if not 1 <= len(quote) <= 1500 or quote not in passage:
        raise ValueError("Select an exact passage from the saved page.")
    return {
        **fields,
        "claim": claim,
        "quote": quote,
        "product": meta["product"],
        "captured": meta["captured"],
        "review_by": meta["review_by"],
        "source": meta["source"],
        "policy": VERSION,
        "verbatim": claim in quote,
    }


def select_source(capture, files, fields, today):
    """Resolve a single cited passage using the same rules for each reader."""
    if not all(isinstance(v, str) for v in fields.values()):
        raise ValueError("Use text for the claim and evidence.")
    claim = fields["claim"].strip()
    if not 1 <= len(claim) <= 1000 or claim not in scoring_text(
        capture["surface"], capture["answer"]
    ):
        raise ValueError("Select exact words from the displayed answer.")
    url = fields["citation"]
    if url not in capture["citations"] or reference_kind(url) != "candidate":
        raise ValueError("Choose a direct reference from this answer.")
    key = market_code(capture["market"]).upper(), page(url)
    for item, meta, passage in snapshots(files, today).get(key, []):
        if item["id"] == fields["file"]:
            return item, meta, passage, claim
    raise ValueError("Use a current web capture with the cited URL and matching market.")
